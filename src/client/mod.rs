//! `PyClient` — the PyO3 surface of the oxigram core (DESIGN.md §2.3).
//!
//! Threading contract (the M3 coroutine bridge):
//! * every RPC method is an `async fn` — pyo3 wraps it into a native
//!   coroutine, and awaiting it never blocks a thread: the method spawns
//!   its future onto the shared tokio runtime (`Handle::spawn`) and awaits
//!   the `JoinHandle`, so in-flight calls cost no executor threads and
//!   the GIL is free between polls;
//! * results cross the boundary as JSON text, primitives, or (for the
//!   update hot path) dicts built straight from the schema tree — never
//!   Python objects shaped below the schema;
//! * errors surface as `OxigramError` carrying a JSON payload which the
//!   Python layer maps onto the Pyrogram error hierarchy
//!   (`oxigram/errors.py`).
//!
//! Layout: `methods/` holds one file per `#[pymethods]` method; the
//! sibling modules hold the shared machinery each group of methods is
//! built on (`bridge` payloads, `peers` resolution/ingestion, `messaging`
//! send-path helpers, `media` uploads, `admin` rights, `auth` login
//! completion, `updates` stream machinery, `downloads` file locations).

mod admin;
mod auth;
// the boundary payloads other core modules (`file_id`, `migration`) raise
// through too
pub(crate) mod bridge;
mod downloads;
mod media;
mod messaging;
mod methods;
mod peers;
mod updates;

use std::collections::HashMap;
use std::sync::atomic::AtomicBool;
use std::sync::{Arc, Mutex};

use grammers_client::client::{Client, UpdateStream};
use grammers_client::peer::Peer;
use grammers_client::sender::SenderPoolFatHandle;
use grammers_session::storages::SqliteSession;
use grammers_session::types::PeerRef;
use grammers_session::updates::UpdatesLike;
use pyo3::prelude::*;
use tokio::sync::{mpsc, oneshot};

// ---------------------------------------------------------------------------
// PyClient

#[pyclass]
pub struct PyClient {
    api_id: i32,
    api_hash: String,
    client: Client,
    /// The sqlite session behind the pool — raw invocations need it to
    /// persist peers the wire returns (`cache_peer`) and to resolve
    /// mention-name entities, the two side-jobs grammers' high-level
    /// methods used to do for us.
    session: Arc<SqliteSession>,
    handle: SenderPoolFatHandle,
    /// marked chat id -> peer ref (access hash), filled from updates and sends.
    peers: Mutex<HashMap<i64, PeerRef>>,
    /// marked chat id -> full peer object (names included), filled from
    /// updates and resolutions. Private-chat sends reply with
    /// `updateShortSentMessage`, which carries no peer list, so the returned
    /// message's chat is filled from here — without it every private send
    /// would cost an extra resolve round trip.
    peers_full: Arc<Mutex<HashMap<i64, Peer>>>,
    /// update receiver from the sender pool, consumed by `start_updates`.
    updates_rx: Mutex<Option<mpsc::UnboundedReceiver<UpdatesLike>>>,
    /// the grammers update stream once pumping has started. Shared with the
    /// spawned `next_update` tasks, which return it through a `StreamGuard`
    /// on every exit path.
    stream: Arc<Mutex<Option<UpdateStream>>>,
    /// per-call cancellation sender while `next_update` is in flight.
    cancel_slot: Mutex<Option<oneshot::Sender<()>>>,
    stopped: AtomicBool,
}
