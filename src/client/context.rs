//! The execution context every native call runs in: `Ctx` bundles the
//! client and the shared caches a spawned task needs, and `PyClient::run`
//! spawns the call onto the shared runtime and maps both failure channels
//! (task panic, JSON error payload) onto `OxigramError`.
//!
//! Because the caches are shared (`Arc`), a task writes them directly —
//! every peer a reply carries lands in both maps before the call returns,
//! and nothing has to be threaded back out of the task.

use std::collections::HashMap;
use std::future::Future;
use std::sync::{Arc, Mutex};

use grammers_client::client::Client;
use grammers_client::peer::Peer;
use grammers_session::storages::SqliteSession;
use grammers_session::types::PeerRef;
use pyo3::prelude::*;

use crate::client::bridge::{native_task_panic, to_py_err, CoreResult};
use crate::client::PyClient;
use crate::runtime::runtime;

/// marked chat id -> peer ref (access hash).
pub(crate) type RefCache = Arc<Mutex<HashMap<i64, PeerRef>>>;
/// marked chat id -> full peer object (names included).
pub(crate) type PeerCache = Arc<Mutex<HashMap<i64, Peer>>>;

/// What a spawned native call works with: the client, its sqlite session
/// and the two peer caches. Cheap to clone (handles and `Arc`s only); the
/// peer resolution and ingestion methods live in `peers`.
#[derive(Clone)]
pub(crate) struct Ctx {
    pub(crate) client: Client,
    /// The sqlite session behind the pool — raw invocations need it to
    /// persist peers the wire returns and to resolve mention-name entities.
    pub(crate) session: Arc<SqliteSession>,
    pub(super) peers: RefCache,
    pub(super) peers_full: PeerCache,
}

impl PyClient {
    pub(crate) fn ctx(&self) -> Ctx {
        Ctx {
            client: self.client.clone(),
            session: Arc::clone(&self.session),
            peers: Arc::clone(&self.peers),
            peers_full: Arc::clone(&self.peers_full),
        }
    }

    /// Run a native call on the shared runtime: `f` builds the future from
    /// a fresh `Ctx`, the future is spawned (so awaiting it never blocks a
    /// thread and holds no GIL), and a task panic or an error payload
    /// surfaces as `OxigramError`.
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
