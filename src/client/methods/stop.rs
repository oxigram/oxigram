//! `PyClient::stop` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Cancel any in-flight `next_update`, sync update state, close connections.
    /// `updates_only` leaves the sender pool alive so in-flight handler calls
    /// (e.g. replies) can still complete while the dispatcher drains.
    #[pyo3(signature = (updates_only = false))]
    async fn stop(&self, updates_only: bool) -> PyResult<()> {
        self.stopped.store(true, Ordering::SeqCst);
        if let Some(tx) = self.cancel_slot.lock().unwrap().take() {
            let _ = tx.send(());
        }

        // Sync the update state before quitting the pool — the persisted
        // state is what a restart's catch-up replays from.
        let stream = self.stream.lock().unwrap().take();
        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                if let Some(stream) = stream {
                    let _ = stream.sync_update_state().await;
                }
            })
            .await
            .map_err(native_task_panic)?;

        // Ask the pool runner to finish; the session (sqlite) is already persisted.
        if !updates_only {
            self.handle.quit();
        }
        Ok(())
    }
}
