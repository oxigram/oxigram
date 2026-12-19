//! Pyrogram's session file as grammers' session storage.
//!
//! `PyrogramSession` implements `grammers_session::Session` over the sqlite
//! layout Pyrogram 2.0.106 reads and writes (schema version 3), so a
//! `{name}.session` file moves between Pyrogram and oxigram unchanged:
//!
//! * `sessions` holds one row: the home DC, its 256-byte auth key, the API
//!   id, the test-mode flag, the save date and the signed-in account
//!   (`user_id`, `is_bot`). The auth keys of other DCs live in memory only,
//!   as in Pyrogram, which makes media-DC keys afresh on every run.
//! * `peers` caches access hashes by marked (Bot API) id, with Pyrogram's
//!   type names (`user`, `bot`, `group`, `channel`, `supergroup`) and the
//!   lowercased username and phone number it looks peers up by.
//! * The update state (pts, qts, date, seq and each channel's pts), which
//!   Pyrogram does not keep, goes in two tables of oxigram's own,
//!   `oxigram_update_state` and `oxigram_channel_state`; Pyrogram ignores
//!   them.
//!
//! The same code backs in-memory sessions (`in_memory`, `session_string`),
//! on an in-memory sqlite database.
//!
//! Peer and update-state writes are committed by a thread of their own;
//! peer writes are skipped when they would change nothing (`writer`).

mod writer;

use std::collections::HashMap;
use std::fmt;
use std::net::{Ipv4Addr, Ipv6Addr, SocketAddrV4, SocketAddrV6};
use std::path::Path;
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use grammers_session::types::{
    ChannelKind, ChannelState, DcOption, PeerAuth, PeerId, PeerInfo, PeerKind, UpdateState,
    UpdatesState,
};
use grammers_session::{BoxFuture, Session};
use grammers_tl_types as tl;
use rusqlite::{params, Connection, OptionalExtension};

use writer::{Op, Writer};

/// The Pyrogram schema version this module writes and reads.
pub(crate) const SCHEMA_VERSION: i64 = 3;

/// Pyrogram's tables, indexes and trigger (schema version 3).
const PYROGRAM_SCHEMA: &str = "
CREATE TABLE sessions
(
    dc_id     INTEGER PRIMARY KEY,
    api_id    INTEGER,
    test_mode INTEGER,
    auth_key  BLOB,
    date      INTEGER NOT NULL,
    user_id   INTEGER,
    is_bot    INTEGER
);

CREATE TABLE peers
(
    id             INTEGER PRIMARY KEY,
    access_hash    INTEGER,
    type           INTEGER NOT NULL,
    username       TEXT,
    phone_number   TEXT,
    last_update_on INTEGER NOT NULL DEFAULT (CAST(STRFTIME('%s', 'now') AS INTEGER))
);

CREATE TABLE version
(
    number INTEGER PRIMARY KEY
);

CREATE INDEX idx_peers_id ON peers (id);
CREATE INDEX idx_peers_username ON peers (username);
CREATE INDEX idx_peers_phone_number ON peers (phone_number);

CREATE TRIGGER trg_peers_last_update_on
    AFTER UPDATE
    ON peers
BEGIN
    UPDATE peers
    SET last_update_on = CAST(STRFTIME('%s', 'now') AS INTEGER)
    WHERE id = NEW.id;
END;
";

/// oxigram's own tables: the update state of the account `user_id` signed
/// in as, and the pts of each channel for the account that kept it.
const OXIGRAM_SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS oxigram_update_state
(
    id      INTEGER PRIMARY KEY CHECK (id = 0),
    user_id INTEGER NOT NULL,
    pts     INTEGER NOT NULL,
    qts     INTEGER NOT NULL,
    date    INTEGER NOT NULL,
    seq     INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS oxigram_channel_state
(
    id      INTEGER PRIMARY KEY,
    pts     INTEGER NOT NULL,
    user_id INTEGER
);
";

/// The DC a new session starts at, as in Pyrogram.
const DEFAULT_DC: i32 = 2;

/// Telegram's production datacenters (public constants, the addresses
/// Pyrogram and grammers hardcode; MTProto speaks on port 443).
const PRODUCTION_DCS: [(i32, Ipv4Addr, Ipv6Addr); 5] = [
    (
        1,
        Ipv4Addr::new(149, 154, 175, 53),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf001, 0, 0, 0, 0xa),
    ),
    (
        2,
        Ipv4Addr::new(149, 154, 167, 41),
        Ipv6Addr::new(0x2001, 0x67c, 0x4e8, 0xf002, 0, 0, 0, 0xa),
    ),
    (
        3,
        Ipv4Addr::new(149, 154, 175, 100),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf003, 0, 0, 0, 0xa),
    ),
    (
        4,
        Ipv4Addr::new(149, 154, 167, 92),
        Ipv6Addr::new(0x2001, 0x67c, 0x4e8, 0xf004, 0, 0, 0, 0xa),
    ),
    (
        5,
        Ipv4Addr::new(91, 108, 56, 104),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23f, 0xf005, 0, 0, 0, 0xa),
    ),
];

/// Telegram's test datacenters (`test_mode`).
const TEST_DCS: [(i32, Ipv4Addr, Ipv6Addr); 3] = [
    (
        1,
        Ipv4Addr::new(149, 154, 175, 10),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf001, 0, 0, 0, 0xe),
    ),
    (
        2,
        Ipv4Addr::new(149, 154, 167, 40),
        Ipv6Addr::new(0x2001, 0x67c, 0x4e8, 0xf002, 0, 0, 0, 0xe),
    ),
    (
        3,
        Ipv4Addr::new(149, 154, 175, 117),
        Ipv6Addr::new(0x2001, 0xb28, 0xf23d, 0xf003, 0, 0, 0, 0xe),
    ),
];

/// The DC options a session starts with: every known DC, without keys.
fn known_dcs(test_mode: bool) -> HashMap<i32, DcOption> {
    let table: &[(i32, Ipv4Addr, Ipv6Addr)] = if test_mode {
        &TEST_DCS
    } else {
        &PRODUCTION_DCS
    };
    table
        .iter()
        .map(|&(id, ipv4, ipv6)| {
            let option = DcOption {
                id,
                ipv4: SocketAddrV4::new(ipv4, 443),
                ipv6: SocketAddrV6::new(ipv6, 443, 0, 0),
                auth_key: None,
            };
            (id, option)
        })
        .collect()
}

/// A failed session read or write.
#[derive(Debug)]
pub struct SessionError(String);

impl fmt::Display for SessionError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for SessionError {}

impl From<rusqlite::Error> for SessionError {
    fn from(e: rusqlite::Error) -> Self {
        Self(e.to_string())
    }
}

type Result<T> = std::result::Result<T, SessionError>;

/// What a Pyrogram session string holds: DC, API id (absent in old
/// strings), test-mode flag, auth key, user id and bot flag.
pub struct SessionSeed {
    pub dc_id: i32,
    pub api_id: Option<i32>,
    pub test_mode: bool,
    pub auth_key: Vec<u8>,
    pub user_id: i64,
    pub is_bot: bool,
}

/// The `sessions` row, as `export_session_string` packs it.
#[derive(Debug, PartialEq)]
pub struct SessionRow {
    pub dc_id: i32,
    pub api_id: Option<i32>,
    pub test_mode: bool,
    pub auth_key: Option<Vec<u8>>,
    pub user_id: Option<i64>,
    pub is_bot: Option<bool>,
}

/// What the hot paths read without touching the database.
struct State {
    home_dc: i32,
    dcs: HashMap<i32, DcOption>,
    user_id: Option<i64>,
    is_bot: Option<bool>,
}

/// A Pyrogram session (see the module docs).
pub struct PyrogramSession {
    db: Arc<Mutex<Connection>>,
    state: Mutex<State>,
    /// Commits the peer cache (its own thread).
    writer: Writer,
}

impl PyrogramSession {
    /// Open (or create) the session file at `path`, or an in-memory session
    /// when `path` is `None`. `seed` fills the session from a session string,
    /// as Pyrogram does for in-memory sessions.
    ///
    /// A session without an auth key or a signed-in account starts over as
    /// Pyrogram's does: home DC 2, no key, `api_id` and `test_mode` taken
    /// from the client. Otherwise the stored `test_mode` wins.
    pub fn open(
        path: Option<&Path>,
        api_id: i32,
        test_mode: bool,
        seed: Option<SessionSeed>,
    ) -> Result<Self> {
        let (db, fresh) = match path {
            Some(path) => {
                let fresh = !path.is_file();
                (Connection::open(path)?, fresh)
            }
            None => (Connection::open_in_memory()?, true),
        };
        db.busy_timeout(Duration::from_secs(1))?;
        if fresh {
            create(&db)?;
        } else {
            migrate(&db)?;
        }
        db.execute_batch(OXIGRAM_SCHEMA)?;
        // Before the channel states had their account, they all belonged to
        // the account of the primary state.
        if !has_columns(&db, "oxigram_channel_state", &["user_id"])? {
            db.execute_batch(
                "BEGIN; \
                 ALTER TABLE oxigram_channel_state ADD user_id INTEGER; \
                 UPDATE oxigram_channel_state \
                 SET user_id = (SELECT user_id FROM oxigram_update_state); \
                 COMMIT;",
            )?;
        }
        if let Some(seed) = seed {
            write_seed(&db, &seed)?;
        }

        let mut row = read_row(&db)?;
        let empty = row.auth_key.as_ref().is_none_or(|key| key.len() != 256)
            || row.user_id.is_none()
            || row.is_bot.is_none();
        if empty {
            row = SessionRow {
                dc_id: DEFAULT_DC,
                api_id: Some(api_id),
                test_mode,
                auth_key: None,
                user_id: None,
                is_bot: None,
            };
            db.execute(
                "UPDATE sessions SET dc_id = ?1, api_id = ?2, test_mode = ?3, auth_key = NULL, \
                 date = 0, user_id = NULL, is_bot = NULL",
                params![row.dc_id, api_id, test_mode],
            )?;
            db.execute("DELETE FROM oxigram_update_state", [])?;
            db.execute("DELETE FROM oxigram_channel_state", [])?;
        } else if row.api_id.is_none() {
            db.execute("UPDATE sessions SET api_id = ?1", [api_id])?;
            row.api_id = Some(api_id);
        }

        let mut dcs = known_dcs(row.test_mode);
        let home = dcs.get_mut(&row.dc_id).ok_or_else(|| {
            SessionError(format!(
                "the session's home DC {} is not a known datacenter",
                row.dc_id
            ))
        })?;
        home.auth_key = row.auth_key.as_deref().and_then(|key| key.try_into().ok());

        // A session file of another Pyrogram fork may lack the lookup columns.
        let lookup_columns = has_columns(&db, "peers", &["username", "phone_number"])?;
        let db = Arc::new(Mutex::new(db));
        Ok(Self {
            writer: Writer::start(Arc::clone(&db), lookup_columns)?,
            db,
            state: Mutex::new(State {
                home_dc: row.dc_id,
                dcs,
                user_id: row.user_id,
                is_bot: row.is_bot,
            }),
        })
    }

    /// The database, once every queued peer write is in it.
    fn db(&self) -> MutexGuard<'_, Connection> {
        self.writer.flush();
        self.db_now()
    }

    /// The database as it is, queued writes or not.
    fn db_now(&self) -> MutexGuard<'_, Connection> {
        self.db.lock().unwrap_or_else(|e| e.into_inner())
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(|e| e.into_inner())
    }

    /// The `sessions` row.
    pub fn row(&self) -> Result<SessionRow> {
        read_row(&self.db())
    }

    /// Whether an account is signed in (Pyrogram's `connect` result).
    pub fn is_authorized(&self) -> bool {
        self.state().user_id.is_some()
    }

    /// Stamp the save date, as Pyrogram does when it stops.
    pub fn save(&self) -> Result<()> {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |d| d.as_secs() as i64);
        self.db().execute("UPDATE sessions SET date = ?1", [now])?;
        Ok(())
    }

    /// Cache the users and chats of a reply the way Pyrogram does: every
    /// non-min peer replaces its row, with its lowercased (first) username
    /// and, for users, phone number. `peers` (grammers' views of the same
    /// reply) are cached as `cache_peers` does, in the same transaction.
    ///
    /// The writes are queued (see `writer`); this does not wait for them.
    pub fn record_peers(
        &self,
        users: &[tl::enums::User],
        chats: &[tl::enums::Chat],
        peers: &[PeerInfo],
    ) {
        let mut ops: Vec<Op> = users
            .iter()
            .filter_map(user_row)
            .chain(chats.iter().filter_map(chat_row))
            .map(Op::Replace)
            .collect();
        for peer in peers {
            self.peer_ops(peer, &mut ops);
        }
        self.writer.submit(ops);
    }

    /// The `PeerInfo` of a peers row.
    fn peer_from_row(&self, id: PeerId) -> Result<Option<PeerInfo>> {
        let Some(marked) = id.bot_api_dialog_id() else {
            return Ok(None);
        };
        self.writer.wait_for(marked);
        let row: Option<(Option<i64>, Option<String>)> = self
            .db_now()
            .prepare_cached("SELECT access_hash, type FROM peers WHERE id = ?1")?
            .query_row([marked], |r| Ok((r.get(0)?, r.get(1)?)))
            .optional()?;
        let Some((access_hash, kind)) = row else {
            return Ok(None);
        };
        let auth = access_hash.map(PeerAuth::from_hash);
        let bare = id.bare_id_unchecked();
        Ok(Some(match id.kind() {
            PeerKind::User => {
                let state = self.state();
                PeerInfo::User {
                    id: bare,
                    auth,
                    bot: kind.as_deref().map(|kind| kind == "bot"),
                    is_self: state.user_id.map(|me| me == bare),
                }
            }
            PeerKind::Chat => PeerInfo::Chat { id: bare },
            PeerKind::Channel => PeerInfo::Channel {
                id: bare,
                auth,
                kind: match kind.as_deref() {
                    Some("channel") => Some(ChannelKind::Broadcast),
                    Some("supergroup") => Some(ChannelKind::Megagroup),
                    _ => None,
                },
            },
        }))
    }

    /// The writes of one `PeerInfo` (grammers' view of a peer, without
    /// username or phone): the access hash and type of its row, keeping what
    /// it does not know. A peer without an access hash (a min peer) only
    /// marks the signed-in account.
    fn peer_ops(&self, peer: &PeerInfo, ops: &mut Vec<Op>) {
        let (marked, access_hash, kind, default_kind) = match *peer {
            PeerInfo::User {
                id,
                auth,
                bot,
                is_self,
            } => {
                if is_self == Some(true) {
                    let mut state = self.state();
                    let is_bot = bot.or(state.is_bot);
                    if state.user_id != Some(id) || state.is_bot != is_bot {
                        state.user_id = Some(id);
                        state.is_bot = is_bot;
                        ops.push(Op::SetSelf {
                            user_id: id,
                            is_bot,
                        });
                    }
                }
                let kind = bot.map(|bot| if bot { "bot" } else { "user" });
                (
                    PeerId::user_unchecked(id),
                    auth.map(|a| a.hash()),
                    kind,
                    "user",
                )
            }
            PeerInfo::Chat { id } => (PeerId::chat_unchecked(id), Some(0), Some("group"), "group"),
            PeerInfo::Channel { id, auth, kind } => {
                let kind = kind.map(|kind| match kind {
                    ChannelKind::Megagroup | ChannelKind::Gigagroup => "supergroup",
                    ChannelKind::Broadcast | ChannelKind::Community => "channel",
                });
                (
                    PeerId::channel_unchecked(id),
                    auth.map(|a| a.hash()),
                    kind,
                    "channel",
                )
            }
        };
        if let Some(access_hash) = access_hash {
            ops.push(Op::Upsert {
                id: marked.bot_api_dialog_id_unchecked(),
                access_hash,
                kind,
                default_kind,
            });
        }
    }
}

/// A `peers` row as Pyrogram writes it.
struct PeerRow {
    id: i64,
    access_hash: Option<i64>,
    kind: &'static str,
    username: Option<String>,
    phone: Option<String>,
}

/// A username as Pyrogram keys it: the main one, else the first of the
/// collectible ones, lowercased.
fn lookup_username(
    main: Option<&String>,
    all: Option<&Vec<tl::enums::Username>>,
) -> Option<String> {
    main.or_else(|| {
        all.and_then(|all| all.first())
            .map(|tl::enums::Username::Username(u)| &u.username)
    })
    .map(|username| username.to_lowercase())
}

fn user_row(user: &tl::enums::User) -> Option<PeerRow> {
    let tl::enums::User::User(user) = user else {
        return None;
    };
    if user.min {
        return None;
    }
    Some(PeerRow {
        id: user.id,
        access_hash: user.access_hash,
        kind: if user.bot { "bot" } else { "user" },
        username: lookup_username(user.username.as_ref(), user.usernames.as_ref()),
        phone: user.phone.clone(),
    })
}

fn chat_row(chat: &tl::enums::Chat) -> Option<PeerRow> {
    let channel_kind = |broadcast: bool| if broadcast { "channel" } else { "supergroup" };
    match chat {
        tl::enums::Chat::Chat(tl::types::Chat { id, .. })
        | tl::enums::Chat::Forbidden(tl::types::ChatForbidden { id, .. }) => Some(PeerRow {
            id: -id,
            access_hash: Some(0),
            kind: "group",
            username: None,
            phone: None,
        }),
        tl::enums::Chat::Channel(channel) if !channel.min => Some(PeerRow {
            id: PeerId::channel_unchecked(channel.id).bot_api_dialog_id_unchecked(),
            access_hash: channel.access_hash,
            kind: channel_kind(channel.broadcast),
            username: lookup_username(channel.username.as_ref(), channel.usernames.as_ref()),
            phone: None,
        }),
        tl::enums::Chat::ChannelForbidden(channel) => Some(PeerRow {
            id: PeerId::channel_unchecked(channel.id).bot_api_dialog_id_unchecked(),
            access_hash: Some(channel.access_hash),
            kind: channel_kind(channel.broadcast),
            username: None,
            phone: None,
        }),
        _ => None,
    }
}

/// Create Pyrogram's schema with its initial row, in one transaction.
fn create(db: &Connection) -> Result<()> {
    db.execute_batch(&format!(
        "BEGIN; {PYROGRAM_SCHEMA} \
         INSERT INTO version VALUES ({SCHEMA_VERSION}); \
         INSERT INTO sessions VALUES ({DEFAULT_DC}, NULL, NULL, NULL, 0, NULL, NULL); \
         COMMIT;"
    ))?;
    Ok(())
}

/// Bring a session file of an older Pyrogram schema up to version 3, as
/// Pyrogram does on open (version 1 drops the peer cache, version 2 gains
/// `api_id`). Newer versions are left alone.
fn migrate(db: &Connection) -> Result<()> {
    let version: i64 = db
        .query_row("SELECT number FROM version", [], |r| r.get(0))
        .map_err(|e| SessionError(format!("not a Pyrogram session file: {e}")))?;
    if version >= SCHEMA_VERSION {
        return Ok(());
    }
    if version <= 1 {
        db.execute("DELETE FROM peers", [])?;
    }
    if version <= 2 {
        db.execute("ALTER TABLE sessions ADD api_id INTEGER", [])?;
    }
    db.execute("UPDATE version SET number = ?1", [SCHEMA_VERSION])?;
    Ok(())
}

fn read_row(db: &Connection) -> Result<SessionRow> {
    db.query_row(
        "SELECT dc_id, api_id, test_mode, auth_key, user_id, is_bot FROM sessions",
        [],
        |r| {
            Ok(SessionRow {
                dc_id: r.get(0)?,
                api_id: r.get(1)?,
                test_mode: r.get::<_, Option<bool>>(2)?.unwrap_or(false),
                auth_key: r.get(3)?,
                user_id: r.get(4)?,
                is_bot: r.get(5)?,
            })
        },
    )
    .optional()?
    .ok_or_else(|| SessionError("the session file has no sessions row".into()))
}

/// Fill the `sessions` row from a session string.
fn write_seed(db: &Connection, seed: &SessionSeed) -> Result<()> {
    if seed.auth_key.len() != 256 {
        return Err(SessionError(
            "a session string's auth key is 256 bytes".into(),
        ));
    }
    db.execute(
        "UPDATE sessions SET dc_id = ?1, api_id = COALESCE(?2, api_id), test_mode = ?3, \
         auth_key = ?4, date = 0, user_id = ?5, is_bot = ?6",
        params![
            seed.dc_id,
            seed.api_id,
            seed.test_mode,
            seed.auth_key,
            seed.user_id,
            seed.is_bot
        ],
    )?;
    Ok(())
}

fn has_columns(db: &Connection, table: &str, columns: &[&str]) -> Result<bool> {
    let mut stmt = db.prepare(&format!("PRAGMA table_info({table})"))?;
    let names: Vec<String> = stmt
        .query_map([], |r| r.get::<_, String>(1))?
        .collect::<std::result::Result<_, _>>()?;
    Ok(columns
        .iter()
        .all(|column| names.iter().any(|name| name == column)))
}

impl Session for PyrogramSession {
    type Error = SessionError;

    fn home_dc_id(&self) -> Result<i32> {
        Ok(self.state().home_dc)
    }

    fn set_home_dc_id(&self, dc_id: i32) -> BoxFuture<'_, Result<()>> {
        Box::pin(async move {
            let key = {
                let mut state = self.state();
                state.home_dc = dc_id;
                state.dcs.get(&dc_id).and_then(|option| option.auth_key)
            };
            self.db().execute(
                "UPDATE sessions SET dc_id = ?1, auth_key = ?2",
                params![dc_id, key.as_ref().map(|key| &key[..])],
            )?;
            Ok(())
        })
    }

    fn dc_option(&self, dc_id: i32) -> Result<Option<DcOption>> {
        Ok(self.state().dcs.get(&dc_id).cloned())
    }

    fn set_dc_option(&self, dc_option: &DcOption) -> BoxFuture<'_, Result<()>> {
        let dc_option = dc_option.clone();
        Box::pin(async move {
            let is_home = {
                let mut state = self.state();
                state.dcs.insert(dc_option.id, dc_option.clone());
                state.home_dc == dc_option.id
            };
            if is_home {
                self.db().execute(
                    "UPDATE sessions SET auth_key = ?1",
                    [dc_option.auth_key.as_ref().map(|key| &key[..])],
                )?;
            }
            Ok(())
        })
    }

    fn peer(&self, peer: PeerId) -> BoxFuture<'_, Result<Option<PeerInfo>>> {
        Box::pin(async move {
            if peer != PeerId::self_user() {
                return self.peer_from_row(peer);
            }
            let (me, is_bot) = {
                let state = self.state();
                (state.user_id, state.is_bot)
            };
            let Some(me) = me else {
                return Ok(None);
            };
            let auth = match PeerId::user(me).map(|id| self.peer_from_row(id)) {
                Some(Ok(Some(info))) => info.auth(),
                Some(Err(e)) => return Err(e),
                _ => None,
            };
            Ok(Some(PeerInfo::User {
                id: me,
                auth,
                bot: is_bot,
                is_self: Some(true),
            }))
        })
    }

    /// Queued, as `record_peers` is.
    fn cache_peer(&self, peer: PeerInfo) -> BoxFuture<'_, Result<()>> {
        self.cache_peers(vec![peer])
    }

    /// Queued, as `record_peers` is.
    fn cache_peers(&self, peers: Vec<PeerInfo>) -> BoxFuture<'_, Result<()>> {
        Box::pin(async move {
            self.record_peers(&[], &[], &peers);
            Ok(())
        })
    }

    fn updates_state(&self) -> BoxFuture<'_, Result<UpdatesState>> {
        Box::pin(async move {
            let Some(me) = self.state().user_id else {
                return Ok(UpdatesState::default());
            };
            let db = self.db();
            let primary: Option<(i32, i32, i32, i32)> = db
                .query_row(
                    "SELECT pts, qts, date, seq FROM oxigram_update_state WHERE user_id = ?1",
                    [me],
                    |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
                )
                .optional()?;
            // A state saved for another account (the file was signed in
            // again elsewhere) is no use: start over.
            let Some((pts, qts, date, seq)) = primary else {
                return Ok(UpdatesState::default());
            };
            // Channel states another account kept stay out, as above.
            let channels = db
                .prepare("SELECT id, pts FROM oxigram_channel_state WHERE user_id = ?1")?
                .query_map([me], |r| {
                    Ok(ChannelState {
                        id: r.get(0)?,
                        pts: r.get(1)?,
                    })
                })?
                .collect::<std::result::Result<_, _>>()?;
            Ok(UpdatesState {
                pts,
                qts,
                date,
                seq,
                channels,
            })
        })
    }

    /// Queued, as `record_peers` is: every update moves the state, and
    /// committing it there put a disk sync in front of every handler.
    /// Reads of the state (`updates_state`) wait for the queue.
    fn set_update_state(&self, update: UpdateState) -> BoxFuture<'_, Result<()>> {
        Box::pin(async move {
            // Nothing to keep before an account signs in.
            if let Some(user_id) = self.state().user_id {
                self.writer
                    .submit(vec![Op::UpdateState { user_id, update }]);
            }
            Ok(())
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::tests::{raw_user, tl_channel, tl_group};
    use crate::runtime::runtime;

    fn memory() -> PyrogramSession {
        PyrogramSession::open(None, 12345, false, None).unwrap()
    }

    fn seeded(user_id: i64, is_bot: bool) -> PyrogramSession {
        let seed = SessionSeed {
            dc_id: 4,
            api_id: Some(12345),
            test_mode: false,
            auth_key: vec![7; 256],
            user_id,
            is_bot,
        };
        PyrogramSession::open(None, 12345, false, Some(seed)).unwrap()
    }

    fn user(id: i64, access_hash: Option<i64>, min: bool) -> tl::enums::User {
        let tl::enums::User::User(mut user) = raw_user(None) else {
            unreachable!()
        };
        user.id = id;
        user.access_hash = access_hash;
        user.min = min;
        user.username = Some("Alice".into());
        user.phone = Some("15551234567".into());
        user.into()
    }

    fn peer_rows(session: &PyrogramSession) -> Vec<(i64, Option<i64>, String, Option<String>)> {
        session
            .db()
            .prepare("SELECT id, access_hash, type, username FROM peers ORDER BY id")
            .unwrap()
            .query_map([], |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)))
            .unwrap()
            .collect::<std::result::Result<_, _>>()
            .unwrap()
    }

    /// A new session is Pyrogram's blank one: home DC 2, no key, no account.
    #[test]
    fn a_new_session_is_pyrogram_blank() {
        let session = memory();
        assert_eq!(
            session.row().unwrap(),
            SessionRow {
                dc_id: 2,
                api_id: Some(12345),
                test_mode: false,
                auth_key: None,
                user_id: None,
                is_bot: None,
            }
        );
        assert!(!session.is_authorized());
        assert_eq!(session.home_dc_id().unwrap(), 2);
        let dc = session.dc_option(2).unwrap().unwrap();
        assert_eq!(*dc.ipv4.ip(), Ipv4Addr::new(149, 154, 167, 41));
        assert!(dc.auth_key.is_none());
        let db = session.db();
        let version: i64 = db
            .query_row("SELECT number FROM version", [], |r| r.get(0))
            .unwrap();
        assert_eq!(version, SCHEMA_VERSION);
    }

    /// A session string's row is kept, its key is the home DC's, and the
    /// self user resolves.
    #[test]
    fn a_seeded_session_is_signed_in() {
        let session = seeded(777, true);
        assert!(session.is_authorized());
        assert_eq!(session.home_dc_id().unwrap(), 4);
        assert_eq!(
            session.dc_option(4).unwrap().unwrap().auth_key,
            Some([7; 256])
        );
        runtime().block_on(async {
            let me = session.peer(PeerId::self_user()).await.unwrap();
            assert_eq!(
                me,
                Some(PeerInfo::User {
                    id: 777,
                    auth: None,
                    bot: Some(true),
                    is_self: Some(true),
                })
            );
        });
    }

    /// Test mode picks the test datacenters.
    #[test]
    fn test_mode_uses_the_test_datacenters() {
        let session = PyrogramSession::open(None, 1, true, None).unwrap();
        let dc = session.dc_option(2).unwrap().unwrap();
        assert_eq!(*dc.ipv4.ip(), Ipv4Addr::new(149, 154, 167, 40));
        assert!(session.dc_option(4).unwrap().is_none());
        assert!(session.row().unwrap().test_mode);
    }

    /// The home DC's key lands in the row; other DCs' keys stay in memory;
    /// moving home carries the new DC's key.
    #[test]
    fn only_the_home_key_is_stored() {
        let session = memory();
        runtime().block_on(async {
            let mut dc4 = session.dc_option(4).unwrap().unwrap();
            dc4.auth_key = Some([4; 256]);
            session.set_dc_option(&dc4).await.unwrap();
            assert_eq!(session.row().unwrap().auth_key, None);

            let mut dc2 = session.dc_option(2).unwrap().unwrap();
            dc2.auth_key = Some([2; 256]);
            session.set_dc_option(&dc2).await.unwrap();
            assert_eq!(session.row().unwrap().auth_key, Some(vec![2; 256]));

            session.set_home_dc_id(4).await.unwrap();
            let row = session.row().unwrap();
            assert_eq!((row.dc_id, row.auth_key), (4, Some(vec![4; 256])));
        });
    }

    /// Signing in (grammers caches the self user) fills `user_id`/`is_bot`.
    #[test]
    fn caching_the_self_user_signs_in() {
        let session = memory();
        runtime().block_on(async {
            session
                .cache_peer(PeerInfo::User {
                    id: 777,
                    auth: Some(PeerAuth::from_hash(70)),
                    bot: Some(false),
                    is_self: Some(true),
                })
                .await
                .unwrap();
        });
        let row = session.row().unwrap();
        assert_eq!((row.user_id, row.is_bot), (Some(777), Some(false)));
        assert!(session.is_authorized());
        assert_eq!(peer_rows(&session), [(777, Some(70), "user".into(), None)]);
    }

    /// Reply peers are written as Pyrogram writes them; min peers are
    /// skipped, and grammers' own caching keeps the username.
    #[test]
    fn reply_peers_are_recorded_as_pyrogram_does() {
        let session = memory();
        let tl::enums::Chat::Channel(mut channel) = tl_channel(1234, "Chatty", true) else {
            unreachable!()
        };
        channel.access_hash = Some(99);
        channel.username = Some("Chatty".into());
        session.record_peers(
            &[user(42, Some(4242), false), user(43, Some(1), true)],
            &[channel.into(), tl_group(55, "Group")],
            &[],
        );
        assert_eq!(
            peer_rows(&session),
            [
                (
                    -1000000001234,
                    Some(99),
                    "supergroup".into(),
                    Some("chatty".into())
                ),
                (-55, Some(0), "group".into(), None),
                (42, Some(4242), "user".into(), Some("alice".into())),
            ]
        );

        runtime().block_on(async {
            session
                .cache_peer(PeerInfo::User {
                    id: 42,
                    auth: Some(PeerAuth::from_hash(5)),
                    bot: None,
                    is_self: None,
                })
                .await
                .unwrap();
            // a min peer (no hash) changes nothing
            session
                .cache_peer(PeerInfo::Channel {
                    id: 1234,
                    auth: None,
                    kind: None,
                })
                .await
                .unwrap();
            assert_eq!(
                session.peer(PeerId::user(42).unwrap()).await.unwrap(),
                Some(PeerInfo::User {
                    id: 42,
                    auth: Some(PeerAuth::from_hash(5)),
                    bot: Some(false),
                    is_self: None,
                })
            );
            assert_eq!(
                session.peer(PeerId::channel(1234).unwrap()).await.unwrap(),
                Some(PeerInfo::Channel {
                    id: 1234,
                    auth: Some(PeerAuth::from_hash(99)),
                    kind: Some(ChannelKind::Megagroup),
                })
            );
            assert_eq!(
                session.peer(PeerId::chat(55).unwrap()).await.unwrap(),
                Some(PeerInfo::Chat { id: 55 })
            );
        });
        assert_eq!(peer_rows(&session)[2].3.as_deref(), Some("alice"));
    }

    /// The update state round-trips, and is dropped for another account.
    #[test]
    fn the_update_state_belongs_to_its_account() {
        let session = seeded(777, false);
        runtime().block_on(async {
            assert_eq!(
                session.updates_state().await.unwrap(),
                UpdatesState::default()
            );
            session
                .set_update_state(UpdateState::All(UpdatesState {
                    pts: 10,
                    qts: 2,
                    date: 3,
                    seq: 4,
                    channels: vec![ChannelState { id: 1234, pts: 50 }],
                }))
                .await
                .unwrap();
            session
                .set_update_state(UpdateState::Primary {
                    pts: 11,
                    date: 5,
                    seq: 6,
                })
                .await
                .unwrap();
            session
                .set_update_state(UpdateState::Channel { id: 99, pts: 7 })
                .await
                .unwrap();
            let state = session.updates_state().await.unwrap();
            assert_eq!((state.pts, state.qts, state.date, state.seq), (11, 2, 5, 6));
            assert_eq!(state.channels.len(), 2);

            session
                .cache_peer(PeerInfo::User {
                    id: 888,
                    auth: Some(PeerAuth::from_hash(1)),
                    bot: Some(false),
                    is_self: Some(true),
                })
                .await
                .unwrap();
            assert_eq!(session.updates_state().await.unwrap().pts, 0);

            // The new account's state starts afresh, without the channels
            // the other account kept.
            session
                .set_update_state(UpdateState::Primary {
                    pts: 20,
                    date: 8,
                    seq: 9,
                })
                .await
                .unwrap();
            session
                .set_update_state(UpdateState::Channel { id: 555, pts: 3 })
                .await
                .unwrap();
            let state = session.updates_state().await.unwrap();
            assert_eq!((state.pts, state.qts, state.date, state.seq), (20, 0, 8, 9));
            assert_eq!(state.channels, [ChannelState { id: 555, pts: 3 }]);
        });
    }

    /// A file written before the channel states had their account gives
    /// them to the account of its primary state.
    #[test]
    fn old_channel_states_belong_to_the_primary_account() {
        let dir = std::env::temp_dir().join(format!("oxigram-channels-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("old.session");
        let _ = std::fs::remove_file(&path);
        {
            let db = Connection::open(&path).unwrap();
            create(&db).unwrap();
            db.execute_batch(
                "UPDATE sessions SET auth_key = zeroblob(256), user_id = 777, is_bot = 0; \
                 CREATE TABLE oxigram_update_state (id INTEGER PRIMARY KEY CHECK (id = 0), \
                 user_id INTEGER NOT NULL, pts INTEGER NOT NULL, qts INTEGER NOT NULL, \
                 date INTEGER NOT NULL, seq INTEGER NOT NULL); \
                 CREATE TABLE oxigram_channel_state (id INTEGER PRIMARY KEY, pts INTEGER NOT NULL); \
                 INSERT INTO oxigram_update_state VALUES (0, 777, 10, 2, 3, 4); \
                 INSERT INTO oxigram_channel_state VALUES (1234, 50);",
            )
            .unwrap();
        }

        let session = PyrogramSession::open(Some(&path), 1, false, None).unwrap();
        let state = runtime().block_on(session.updates_state()).unwrap();
        assert_eq!(state.pts, 10);
        assert_eq!(state.channels, [ChannelState { id: 1234, pts: 50 }]);
        drop(session);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    fn total_changes(session: &PyrogramSession) -> i64 {
        session
            .db()
            .query_row("SELECT total_changes()", [], |r| r.get(0))
            .unwrap()
    }

    /// A write that would leave its row as it is is not made: neither a
    /// reply's peers seen again, nor grammers' view of a row just written,
    /// nor the signed-in account marked again.
    #[test]
    fn unchanged_peers_are_not_written_again() {
        let session = memory();
        let me = PeerInfo::User {
            id: 42,
            auth: Some(PeerAuth::from_hash(4242)),
            bot: Some(false),
            is_self: Some(true),
        };
        session.record_peers(
            &[user(42, Some(4242), false)],
            &[],
            std::slice::from_ref(&me),
        );
        let written = total_changes(&session);

        session.record_peers(
            &[user(42, Some(4242), false)],
            &[],
            std::slice::from_ref(&me),
        );
        runtime().block_on(session.cache_peer(me)).unwrap();
        assert_eq!(total_changes(&session), written);

        // a new access hash is written
        session.record_peers(&[user(42, Some(1), false)], &[], &[]);
        assert_eq!(total_changes(&session), written + 1);
        assert_eq!(peer_rows(&session)[0].1, Some(1));
    }

    /// A file session in a fresh directory, and a second connection to its
    /// file that can lock it.
    fn locked_file(name: &str) -> (std::path::PathBuf, PyrogramSession, Connection) {
        let dir = std::env::temp_dir().join(format!("oxigram-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("locked.session");
        let session = PyrogramSession::open(Some(&path), 1, false, None).unwrap();
        session.db_now().busy_timeout(Duration::ZERO).unwrap();
        let other = Connection::open(&path).unwrap();
        other.execute_batch("BEGIN EXCLUSIVE").unwrap();
        (dir, session, other)
    }

    /// A write the database refuses while another process holds the file
    /// is tried again until it goes through.
    #[test]
    fn refused_writes_are_tried_again() {
        let (dir, session, other) = locked_file("retry");
        session.record_peers(&[user(42, Some(4242), false)], &[], &[]);
        std::thread::sleep(writer::RETRY_DELAYS[0] / 3);
        other.execute_batch("COMMIT").unwrap();
        assert_eq!(peer_rows(&session).len(), 1);
        drop(session);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    /// A write refused on every attempt is dropped without holding up
    /// readers, and written again the next time it is made.
    #[test]
    fn writes_refused_for_good_are_dropped() {
        let (dir, session, other) = locked_file("give-up");
        session.record_peers(&[user(42, Some(4242), false)], &[], &[]);
        session.writer.flush();
        other.execute_batch("COMMIT").unwrap();
        assert!(peer_rows(&session).is_empty());

        session.record_peers(&[user(42, Some(4242), false)], &[], &[]);
        assert_eq!(peer_rows(&session).len(), 1);
        drop(session);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    /// Queued writes reach the file when the session is dropped.
    #[test]
    fn dropping_the_session_writes_the_queue() {
        let dir = std::env::temp_dir().join(format!("oxigram-session-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("drop.session");
        let _ = std::fs::remove_file(&path);

        let session = PyrogramSession::open(Some(&path), 1, false, None).unwrap();
        session.record_peers(&[user(42, Some(4242), false)], &[], &[]);
        drop(session);

        let reopened = PyrogramSession::open(Some(&path), 1, false, None).unwrap();
        assert_eq!(
            peer_rows(&reopened),
            [(42, Some(4242), "user".into(), Some("alice".into()))]
        );
        drop(reopened);
        std::fs::remove_dir_all(&dir).unwrap();
    }
}
