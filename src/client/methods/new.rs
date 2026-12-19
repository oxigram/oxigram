//! `PyClient::new` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Open the session file, start the connection pool and connect to Telegram.
    #[new]
    #[pyo3(signature = (api_id, api_hash, session_path))]
    fn new(api_id: i32, api_hash: String, session_path: String) -> PyResult<Self> {
        if api_id <= 0 {
            return Err(config_err("api_id must be a positive integer"));
        }

        let (client, session, handle, updates_rx) = runtime().block_on(async {
            let session = match SqliteSession::open(&session_path).await {
                Ok(session) => Arc::new(session),
                Err(e) => {
                    return Err(config_err(format!(
                        "failed to open session file {session_path:?}: {e}"
                    )))
                }
            };

            let SenderPool {
                runner,
                updates,
                handle,
            } = SenderPool::new(Arc::clone(&session), api_id);

            let client = Client::new(handle.clone());
            // Drive the pool on the shared runtime; it lives until quit().
            tokio::spawn(runner.run());

            Ok((client, session, handle, updates))
        })?;

        Ok(Self {
            api_id,
            api_hash,
            client,
            session,
            handle,
            peers: Arc::new(Mutex::new(HashMap::new())),
            peers_full: Arc::new(Mutex::new(HashMap::new())),
            updates_rx: Mutex::new(Some(updates_rx)),
            stream: Arc::new(Mutex::new(None)),
            cancel_slot: Mutex::new(None),
            stopped: AtomicBool::new(false),
        })
    }
}
