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
        let in_flight = match self.cancel_slot.lock().unwrap().take() {
            Some(tx) => tx.send(()).is_ok(),
            None => false,
        };

        // Sync the update state before quitting the pool: the persisted
        // state is what a restart's catch-up replays from. A cancelled
        // `next_update` hands the stream back when its task winds down, so
        // wait for it (bounded) instead of finding the slot empty.
        let slot = Arc::clone(&self.stream);
        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                let mut stream = slot.lock().unwrap().take();
                if in_flight {
                    for _ in 0..200 {
                        if stream.is_some() {
                            break;
                        }
                        tokio::time::sleep(std::time::Duration::from_millis(10)).await;
                        stream = slot.lock().unwrap().take();
                    }
                }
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
