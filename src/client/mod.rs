//! `PyClient`, the Python-facing Telegram client.
//!
//! * Every RPC method is an `async fn`: pyo3 turns it into a coroutine
//!   that spawns the work onto the shared tokio runtime and awaits the
//!   `JoinHandle`, so no thread blocks and the GIL is free between polls.
//! * Results cross as Python objects built from schema values (`Schema`,
//!   see `bridge`) or as primitives; structured arguments arrive as typed
//!   `Arg`s built from Python dicts and lists.
//! * Errors are `OxigramError` with a JSON payload (see `bridge`).
//!
//! `methods/` holds one file per `#[pymethods]` method; the sibling modules
//! are the helpers they share.

mod account;
pub(crate) mod admin;
mod auth;
mod bots;
mod calls;
mod checklists;
mod context;
mod dc_auth;
// Also used by `file_id` and `migration`.
pub(crate) mod bridge;
mod downloads;
mod ephemeral;
mod folders;
mod gifts;
mod inline_results;
mod markup;
mod media;
mod messaging;
mod methods;
mod passport;
mod payments;
mod peers;
mod polls;
mod retry;
mod rich_messages;
mod stickers;
mod stories;
mod updates;
mod widgets;

use std::sync::atomic::AtomicBool;
use std::sync::{Arc, Mutex};

use crate::session::PyrogramSession;
use grammers_client::client::{Client, UpdateStream};
use grammers_client::sender::SenderPoolFatHandle;
use grammers_session::updates::UpdatesLike;
use pyo3::prelude::*;
use tokio::sync::{mpsc, oneshot};

use crate::client::context::{PeerCache, RefCache};
use crate::client::dc_auth::DcAuth;

#[pyclass]
pub struct PyClient {
    api_id: i32,
    api_hash: String,
    client: Client,
    /// The Pyrogram session file behind the pool; also used directly to cache
    /// peers from replies and to resolve mention-name entities.
    session: Arc<PyrogramSession>,
    handle: SenderPoolFatHandle,
    /// marked chat id -> peer ref (access hash), filled from updates and sends.
    peers: RefCache,
    /// marked chat id -> full peer object (names included). Fills the chat
    /// of `updateShortSentMessage` replies, which carry no peers.
    peers_full: PeerCache,
    /// the logins copied to other DCs.
    dc_auth: Arc<DcAuth>,
    /// update receiver from the sender pool, consumed by `start_updates`.
    updates_rx: Mutex<Option<mpsc::Receiver<UpdatesLike>>>,
    /// the update stream once started; the pump holds it while
    /// reading.
    stream: Arc<Mutex<Option<UpdateStream>>>,
    /// cancels the running pump.
    cancel_slot: Mutex<Option<oneshot::Sender<()>>>,
    /// the task reading the stream, started by the first `next_updates`.
    pump: tokio::sync::Mutex<Option<updates::UpdatePump<updates::FetchedUpdate>>>,
    /// whether the pump keeps each update's raw TL, as the last
    /// `next_updates` asked.
    with_raw: Arc<AtomicBool>,
    stopped: AtomicBool,
}
