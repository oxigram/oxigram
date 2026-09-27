//! `PyClient::is_authorized` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// True if the session's auth key has a signed-in account bound.
    ///
    /// Kept on grammers' method: it is a `updates.getState` probe whose
    /// reply (`updates.State`) is *intentionally* discarded — the update
    /// stream owns that state and seeds it from `bot_sign_in` — so there is
    /// no wire data to keep here.
    async fn is_authorized(&self) -> PyResult<bool> {
        let client = self.client.clone();
        let handle = runtime().handle().clone();
        let result: Result<bool, Value> = handle
            .spawn(async move {
                client
                    .is_authorized()
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
            .await
            .map_err(native_task_panic)?;
        result.map_err(to_py_err)
    }
}
