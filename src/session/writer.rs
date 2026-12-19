//! The peer cache's and the update state's writes, made off the caller's
//! path.
//!
//! Every reply and update carries peers for the session to cache, and
//! every update moves the update state. Committing them where they arrive
//! put a disk sync (milliseconds each) in front of every send and every
//! handler, where Pyrogram keeps peers in an open transaction until it
//! stops. Here a thread of its own commits whatever has queued, in one
//! transaction. A peer write that would leave its row as it is is not
//! queued at all, and an update-state write replaces the queued ones it
//! overwrites.
//!
//! Reads wait for the writes they could see: a peer lookup for the
//! pending writes of that peer, anything else for the whole queue
//! (`flush`). The session never reads back an older row than it wrote.
//!
//! A batch the database refuses (another process holding the file locked
//! past the busy timeout, a full disk) is tried again a few times, then
//! dropped. Both are logged to Python's `oxigram.session` logger.

use std::collections::HashMap;
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use grammers_session::types::UpdateState;
use rusqlite::{params, Connection};

use super::{PeerRow, Result, SessionError};

/// How long a row this session wrote is trusted to hold what it wrote
/// before an unchanged write goes through anyway: writing refreshes its
/// `last_update_on`, and Pyrogram stops trusting a username lookup 8 hours
/// after that.
const REFRESH: Duration = Duration::from_secs(60 * 60);

/// The pauses between attempts at a batch the database refused; each
/// attempt also waits out the connection's busy timeout. After the last
/// the batch is dropped, and readers waiting for it go on without it.
#[cfg(not(test))]
const RETRY_DELAYS: [Duration; 3] = [
    Duration::from_millis(100),
    Duration::from_millis(500),
    Duration::from_secs(2),
];
#[cfg(test)]
pub(super) const RETRY_DELAYS: [Duration; 3] = [Duration::from_millis(50); 3];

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
    /// A change to the update state of the account `user_id`.
    UpdateState { user_id: i64, update: UpdateState },
}

impl Op {
    /// The `peers` row this write touches.
    fn peer_id(&self) -> Option<i64> {
        match self {
            Self::Replace(row) => Some(row.id),
            Self::Upsert { id, .. } => Some(*id),
            Self::SetSelf { .. } | Self::UpdateState { .. } => None,
        }
    }

    /// Whether this write leaves nothing of the queued write `older`.
    fn overwrites(&self, older: &Op) -> bool {
        let (
            Self::UpdateState { user_id, update },
            Self::UpdateState {
                user_id: older_user_id,
                update: older,
            },
        ) = (self, older)
        else {
            return false;
        };
        user_id == older_user_id
            && match (update, older) {
                (UpdateState::All(_), _)
                | (UpdateState::Primary { .. }, UpdateState::Primary { .. })
                | (UpdateState::Secondary { .. }, UpdateState::Secondary { .. }) => true,
                (UpdateState::Channel { id, .. }, UpdateState::Channel { id: older, .. }) => {
                    id == older
                }
                _ => false,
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
            Op::SetSelf { .. } | Op::UpdateState { .. } => true,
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
        for op in ops {
            queue.ops.retain(|older| !op.overwrites(older));
            queue.ops.push(op);
        }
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
        let written = write(shared, &ops);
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

/// Commit `ops`, trying again after `RETRY_DELAYS` while the database
/// refuses them.
fn write(shared: &Shared, ops: &[Op]) -> rusqlite::Result<()> {
    let mut delays = RETRY_DELAYS.iter();
    loop {
        let Err(e) = apply(shared, ops) else {
            return Ok(());
        };
        let Some(delay) = delays.next() else {
            warn(format!(
                "gave up on {} session file writes after {} attempts: {e}",
                ops.len(),
                RETRY_DELAYS.len() + 1
            ));
            return Err(e);
        };
        if delays.len() == RETRY_DELAYS.len() - 1 {
            warn(format!(
                "the session file refused {} writes, retrying: {e}",
                ops.len()
            ));
        }
        std::thread::sleep(*delay);
    }
}

/// Log `message` as a warning on Python's `oxigram.session` logger.
///
/// From a thread of its own: the writer must never wait for the GIL, as a
/// thread holding it may be waiting for the writer (a flush, or dropping
/// the session). Nothing is logged without a running interpreter.
fn warn(message: String) -> Option<JoinHandle<()>> {
    use pyo3::prelude::*;

    std::thread::Builder::new()
        .name("oxigram-session-log".into())
        .spawn(move || {
            pyo3::Python::try_attach(|py| {
                let logged = py
                    .import("logging")
                    .and_then(|logging| logging.call_method1("getLogger", ("oxigram.session",)))
                    .and_then(|logger| logger.call_method1("warning", (message,)));
                if let Err(e) = logged {
                    e.write_unraisable(py, None);
                }
            });
        })
        .ok()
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
            Op::UpdateState { user_id, update } => write_update_state(&tx, *user_id, update)?,
        }
    }
    tx.commit()
}

/// Write one change to the update state of the account `me`. A primary
/// state kept for another account starts over.
fn write_update_state(
    tx: &rusqlite::Transaction<'_>,
    me: i64,
    update: &UpdateState,
) -> rusqlite::Result<()> {
    let ensure_row = || {
        tx.prepare_cached(
            "INSERT INTO oxigram_update_state (id, user_id, pts, qts, date, seq) \
             VALUES (0, ?1, 0, 0, 0, 0) \
             ON CONFLICT (id) DO UPDATE SET user_id = excluded.user_id, \
             pts = 0, qts = 0, date = 0, seq = 0 WHERE user_id != excluded.user_id",
        )?
        .execute([me])
    };
    match update {
        UpdateState::All(state) => {
            tx.execute(
                "REPLACE INTO oxigram_update_state (id, user_id, pts, qts, date, seq) \
                 VALUES (0, ?1, ?2, ?3, ?4, ?5)",
                params![me, state.pts, state.qts, state.date, state.seq],
            )?;
            tx.execute("DELETE FROM oxigram_channel_state", [])?;
            let mut stmt = tx.prepare_cached(
                "INSERT INTO oxigram_channel_state (id, pts, user_id) VALUES (?1, ?2, ?3)",
            )?;
            for channel in &state.channels {
                stmt.execute(params![channel.id, channel.pts, me])?;
            }
        }
        UpdateState::Primary { pts, date, seq } => {
            ensure_row()?;
            tx.prepare_cached("UPDATE oxigram_update_state SET pts = ?1, date = ?2, seq = ?3")?
                .execute(params![pts, date, seq])?;
        }
        UpdateState::Secondary { qts } => {
            ensure_row()?;
            tx.prepare_cached("UPDATE oxigram_update_state SET qts = ?1")?
                .execute([qts])?;
        }
        UpdateState::Channel { id, pts } => {
            tx.prepare_cached(
                "REPLACE INTO oxigram_channel_state (id, pts, user_id) VALUES (?1, ?2, ?3)",
            )?
            .execute(params![id, pts, me])?;
        }
    }
    Ok(())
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

    /// Warnings reach Python's `oxigram.session` logger.
    #[test]
    fn warnings_go_to_the_python_logger() {
        use pyo3::prelude::*;

        pyo3::Python::initialize();
        let seen = pyo3::Python::attach(|py| {
            let globals = pyo3::types::PyDict::new(py);
            py.run(
                c"import logging
seen = []
class Collect(logging.Handler):
    def emit(self, record):
        seen.append((record.levelname, record.getMessage()))
logging.getLogger('oxigram.session').addHandler(Collect())",
                Some(&globals),
                None,
            )
            .unwrap();
            globals.get_item("seen").unwrap().unwrap().unbind()
        });
        warn("the disk is full".into()).unwrap().join().unwrap();
        let seen: Vec<(String, String)> =
            pyo3::Python::attach(|py| seen.bind(py).extract().unwrap());
        // Other tests log their refused writes here too.
        assert!(
            seen.contains(&("WARNING".into(), "the disk is full".into())),
            "{seen:?}"
        );
    }

    fn state(user_id: i64, update: UpdateState) -> Op {
        Op::UpdateState { user_id, update }
    }

    /// An update-state write overwrites the queued writes of the same
    /// account and part of the state, and nothing else.
    #[test]
    fn update_states_overwrite_only_what_they_replace() {
        let primary = || {
            state(
                1,
                UpdateState::Primary {
                    pts: 1,
                    date: 1,
                    seq: 1,
                },
            )
        };
        let secondary = || state(1, UpdateState::Secondary { qts: 1 });
        let channel = |id| state(1, UpdateState::Channel { id, pts: 1 });
        let all = || state(1, UpdateState::All(Default::default()));

        assert!(primary().overwrites(&primary()));
        assert!(!primary().overwrites(&secondary()));
        assert!(!primary().overwrites(&all()));
        assert!(secondary().overwrites(&secondary()));
        assert!(channel(5).overwrites(&channel(5)));
        assert!(!channel(5).overwrites(&channel(6)));
        assert!(all().overwrites(&primary()));
        assert!(all().overwrites(&channel(5)));
        assert!(!primary().overwrites(&state(
            2,
            UpdateState::Primary {
                pts: 1,
                date: 1,
                seq: 1
            }
        )));
        assert!(!primary().overwrites(&upsert(1, None)));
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
