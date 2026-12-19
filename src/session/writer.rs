//! The peer cache's writes, made off the caller's path.
//!
//! Every reply and update carries peers for the session to cache.
//! Committing them where they arrive put a disk sync (milliseconds each)
//! in front of every send and every handler, where Pyrogram keeps them in
//! an open transaction until it stops. Here a thread of its own commits
//! whatever has queued, in one transaction, and a write that would leave
//! its row as it is is not queued at all.
//!
//! Reads wait for the writes they could see: a peer lookup for the
//! pending writes of that peer, anything else for the whole queue
//! (`flush`). The session never reads back an older row than it wrote.

use std::collections::HashMap;
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use rusqlite::{params, Connection};

use super::{PeerRow, Result, SessionError};

/// How long a row this session wrote is trusted to hold what it wrote
/// before an unchanged write goes through anyway: writing refreshes its
/// `last_update_on`, and Pyrogram stops trusting a username lookup 8 hours
/// after that.
const REFRESH: Duration = Duration::from_secs(60 * 60);

/// One write to the session file.
pub(super) enum Op {
    /// A peer as Pyrogram writes a reply's peers: the whole row replaced.
    Replace(PeerRow),
    /// grammers' view of a peer: its access hash, and its type when known
    /// (a new row takes `default_kind`).
    Upsert {
        id: i64,
        access_hash: i64,
        kind: Option<&'static str>,
        default_kind: &'static str,
    },
    /// The signed-in account.
    SetSelf { user_id: i64, is_bot: Option<bool> },
}

impl Op {
    /// The `peers` row this write touches.
    fn peer_id(&self) -> Option<i64> {
        match self {
            Self::Replace(row) => Some(row.id),
            Self::Upsert { id, .. } => Some(*id),
            Self::SetSelf { .. } => None,
        }
    }
}

/// What a `peers` row holds, as this session last wrote it.
struct Known {
    access_hash: Option<i64>,
    kind: &'static str,
    /// The username and phone number, unless only grammers' view (which
    /// has neither) has been written.
    lookup: Option<(Option<String>, Option<String>)>,
    written: Instant,
}

/// The rows this session has written, to tell which writes change nothing.
#[derive(Default)]
struct Memo(HashMap<i64, Known>);

impl Memo {
    /// Whether `op` would change its row (or refresh one written longer
    /// than `REFRESH` ago); if so, remember the row as `op` leaves it.
    fn changes(&mut self, op: &Op, now: Instant) -> bool {
        let stale = |known: &Known| now.duration_since(known.written) >= REFRESH;
        match op {
            Op::Replace(row) => {
                let lookup = (row.username.clone(), row.phone.clone());
                if let Some(known) = self.0.get(&row.id) {
                    if known.access_hash == row.access_hash
                        && known.kind == row.kind
                        && known.lookup.as_ref() == Some(&lookup)
                        && !stale(known)
                    {
                        return false;
                    }
                }
                self.0.insert(
                    row.id,
                    Known {
                        access_hash: row.access_hash,
                        kind: row.kind,
                        lookup: Some(lookup),
                        written: now,
                    },
                );
                true
            }
            Op::Upsert {
                id,
                access_hash,
                kind,
                ..
            } => {
                match self.0.get_mut(id) {
                    Some(known) => {
                        if known.access_hash == Some(*access_hash)
                            && kind.is_none_or(|kind| kind == known.kind)
                            && !stale(known)
                        {
                            return false;
                        }
                        known.access_hash = Some(*access_hash);
                        known.kind = kind.unwrap_or(known.kind);
                        known.written = now;
                    }
                    // Without its type the row keeps the type it has,
                    // which this session does not know.
                    None => {
                        if let Some(kind) = *kind {
                            self.0.insert(
                                *id,
                                Known {
                                    access_hash: Some(*access_hash),
                                    kind,
                                    lookup: None,
                                    written: now,
                                },
                            );
                        }
                    }
                }
                true
            }
            Op::SetSelf { .. } => true,
        }
    }
}

/// The writer thread's work, and what readers wait on.
#[derive(Default)]
struct Queue {
    ops: Vec<Op>,
    memo: Memo,
    /// Batches submitted, and batches the writer has finished with.
    submitted: u64,
    finished: u64,
    /// The batch of each peer's latest queued or in-flight write.
    pending: HashMap<i64, u64>,
    closing: bool,
}

struct Shared {
    db: Arc<Mutex<Connection>>,
    /// Whether `peers` has Pyrogram's `username`/`phone_number` columns.
    lookup_columns: bool,
    queue: Mutex<Queue>,
    /// Signalled when work arrives, a batch is finished, or on close.
    changed: Condvar,
}

impl Shared {
    fn queue(&self) -> MutexGuard<'_, Queue> {
        self.queue.lock().unwrap_or_else(|e| e.into_inner())
    }

    fn wait<'a>(&self, queue: MutexGuard<'a, Queue>) -> MutexGuard<'a, Queue> {
        self.changed.wait(queue).unwrap_or_else(|e| e.into_inner())
    }
}

/// The peer cache's writer thread (see the module docs). Dropping it
/// writes what is queued and stops the thread.
pub(super) struct Writer {
    shared: Arc<Shared>,
    thread: Option<JoinHandle<()>>,
}

impl Writer {
    pub(super) fn start(db: Arc<Mutex<Connection>>, lookup_columns: bool) -> Result<Self> {
        let shared = Arc::new(Shared {
            db,
            lookup_columns,
            queue: Mutex::new(Queue::default()),
            changed: Condvar::new(),
        });
        let thread = std::thread::Builder::new()
            .name("oxigram-session".into())
            .spawn({
                let shared = Arc::clone(&shared);
                move || run(&shared)
            })
            .map_err(|e| SessionError(format!("cannot start the session writer: {e}")))?;
        Ok(Self {
            shared,
            thread: Some(thread),
        })
    }

    /// Queue the writes of `ops` that change something, in order, to be
    /// committed together.
    pub(super) fn submit(&self, ops: Vec<Op>) {
        let now = Instant::now();
        let mut queue = self.shared.queue();
        let ops: Vec<Op> = ops
            .into_iter()
            .filter(|op| queue.memo.changes(op, now))
            .collect();
        if ops.is_empty() {
            return;
        }
        queue.submitted += 1;
        let batch = queue.submitted;
        for id in ops.iter().filter_map(Op::peer_id) {
            queue.pending.insert(id, batch);
        }
        queue.ops.extend(ops);
        self.shared.changed.notify_all();
    }

    /// Wait until everything submitted so far is written.
    pub(super) fn flush(&self) {
        let mut queue = self.shared.queue();
        let target = queue.submitted;
        while queue.finished < target {
            queue = self.shared.wait(queue);
        }
    }

    /// Wait until the writes submitted so far for the `peers` row `id` are
    /// written.
    pub(super) fn wait_for(&self, id: i64) {
        let mut queue = self.shared.queue();
        let Some(&target) = queue.pending.get(&id) else {
            return;
        };
        while queue.finished < target {
            queue = self.shared.wait(queue);
        }
    }
}

impl Drop for Writer {
    fn drop(&mut self) {
        self.shared.queue().closing = true;
        self.shared.changed.notify_all();
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }
}

/// The writer thread: commit what has queued, one batch at a time, until
/// closed with nothing left.
fn run(shared: &Shared) {
    loop {
        let (ops, upto) = {
            let mut queue = shared.queue();
            while queue.ops.is_empty() && !queue.closing {
                queue = shared.wait(queue);
            }
            if queue.ops.is_empty() {
                return;
            }
            (std::mem::take(&mut queue.ops), queue.submitted)
        };
        let written = apply(shared, &ops);
        let mut queue = shared.queue();
        if written.is_err() {
            // The rows may not hold what the memo says: write them again.
            queue.memo.0.clear();
        }
        queue.finished = upto;
        queue.pending.retain(|_, batch| *batch > upto);
        shared.changed.notify_all();
    }
}

/// Commit `ops` in one transaction.
fn apply(shared: &Shared, ops: &[Op]) -> rusqlite::Result<()> {
    let mut db = shared.db.lock().unwrap_or_else(|e| e.into_inner());
    let tx = db.transaction()?;
    for op in ops {
        match op {
            Op::Replace(row) if shared.lookup_columns => {
                tx.prepare_cached(
                    "REPLACE INTO peers (id, access_hash, type, username, phone_number) \
                     VALUES (?1, ?2, ?3, ?4, ?5)",
                )?
                .execute(params![
                    row.id,
                    row.access_hash,
                    row.kind,
                    row.username,
                    row.phone
                ])?;
            }
            Op::Replace(row) => {
                tx.prepare_cached(
                    "REPLACE INTO peers (id, access_hash, type) VALUES (?1, ?2, ?3)",
                )?
                .execute(params![row.id, row.access_hash, row.kind])?;
            }
            Op::Upsert {
                id,
                access_hash,
                kind,
                default_kind,
            } => {
                tx.prepare_cached(
                    "INSERT INTO peers (id, access_hash, type) VALUES (?1, ?2, COALESCE(?3, ?4)) \
                     ON CONFLICT (id) DO UPDATE SET access_hash = excluded.access_hash, \
                     type = COALESCE(?3, peers.type)",
                )?
                .execute(params![id, access_hash, kind, default_kind])?;
            }
            Op::SetSelf { user_id, is_bot } => {
                tx.execute(
                    "UPDATE sessions SET user_id = ?1, is_bot = ?2",
                    params![user_id, is_bot],
                )?;
            }
        }
    }
    tx.commit()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(access_hash: i64) -> Op {
        Op::Replace(PeerRow {
            id: 42,
            access_hash: Some(access_hash),
            kind: "user",
            username: Some("alice".into()),
            phone: None,
        })
    }

    fn upsert(access_hash: i64, kind: Option<&'static str>) -> Op {
        Op::Upsert {
            id: 42,
            access_hash,
            kind,
            default_kind: "user",
        }
    }

    /// A row is written again when anything in it changes, or once
    /// `REFRESH` has passed (to keep `last_update_on` fresh).
    #[test]
    fn the_memo_skips_only_fresh_unchanged_rows() {
        let mut memo = Memo::default();
        let now = Instant::now();
        assert!(memo.changes(&row(1), now));
        assert!(!memo.changes(&row(1), now));
        assert!(!memo.changes(&upsert(1, Some("user")), now));
        assert!(!memo.changes(&upsert(1, None), now));
        assert!(memo.changes(&upsert(1, Some("bot")), now));
        assert!(memo.changes(&upsert(2, None), now));
        assert!(memo.changes(&row(2), now), "the row's type changed back");
        assert!(!memo.changes(&row(2), now + REFRESH / 2));
        assert!(memo.changes(&row(2), now + REFRESH));
    }

    /// grammers' view alone does not say what the row's username is, nor,
    /// without a type, what its type is.
    #[test]
    fn an_upsert_alone_does_not_vouch_for_the_row() {
        let mut memo = Memo::default();
        let now = Instant::now();
        assert!(memo.changes(&upsert(1, None), now));
        assert!(memo.changes(&upsert(1, None), now));
        assert!(memo.changes(&upsert(1, Some("user")), now));
        assert!(!memo.changes(&upsert(1, Some("user")), now));
        assert!(memo.changes(&row(1), now));
    }
}
