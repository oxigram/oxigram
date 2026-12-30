//! `Ctx`, what a spawned native call works with, and `PyClient::run`, which
//! spawns the call and maps task panics and error payloads onto
//! `OxigramError`.

use std::collections::HashMap;
use std::future::Future;
use std::sync::{Arc, Mutex};

use crate::session::PyrogramSession;
use grammers_client::client::Client;
use grammers_client::peer::Peer;
use grammers_session::types::PeerRef;
use pyo3::prelude::*;

use crate::client::PyClient;
use crate::client::bridge::{CoreResult, native_task_panic, to_py_err};
use crate::client::dc_auth::DcAuth;
use crate::runtime::runtime;

/// marked chat id -> peer ref (access hash).
pub(crate) type RefCache = Arc<Mutex<HashMap<i64, PeerRef>>>;
/// marked chat id -> full peer object (names included).
pub(crate) type PeerCache = Arc<Mutex<HashMap<i64, Peer>>>;

/// The client, its session and the shared peer caches. Cheap to clone; the
/// peer resolution and caching methods live in `peers`.
#[derive(Clone)]
pub(crate) struct Ctx {
    pub(crate) client: Client,
    pub(crate) session: Arc<PyrogramSession>,
    pub(super) peers: RefCache,
    pub(super) peers_full: PeerCache,
    pub(super) dc_auth: Arc<DcAuth>,
}

impl PyClient {
    pub(crate) fn ctx(&self) -> Ctx {
        Ctx {
            client: self.client.clone(),
            session: Arc::clone(&self.session),
            peers: Arc::clone(&self.peers),
            peers_full: Arc::clone(&self.peers_full),
            dc_auth: Arc::clone(&self.dc_auth),
        }
    }

    /// Spawn the future `f` builds from a fresh `Ctx` onto the shared
    /// runtime and await it; a panic or error payload becomes `OxigramError`.
    pub(crate) async fn run<T, F, Fut>(&self, f: F) -> PyResult<T>
    where
        F: FnOnce(Ctx) -> Fut,
        Fut: Future<Output = CoreResult<T>> + Send + 'static,
        T: Send + 'static,
    {
        let task = f(self.ctx());
        runtime()
            .handle()
            .spawn(task)
            .await
            .map_err(native_task_panic)?
            .map_err(to_py_err)
    }
}
