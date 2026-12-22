use super::*;

#[pymethods]
impl PyClient {
    /// End the update stream (`next_updates` still returns the updates read
    /// before it), sync update state, close connections.
    /// `updates_only` leaves the sender pool alive so in-flight handler calls
    /// (e.g. replies) can still complete while the dispatcher drains.
    #[pyo3(signature = (updates_only = false))]
    async fn stop(&self, updates_only: bool) -> PyResult<()> {
        self.stopped.store(true, Ordering::SeqCst);
        let in_flight = match self.cancel_slot.lock().unwrap().take() {
            Some(tx) => tx.send(()).is_ok(),
            None => false,
        };

        // Persist the update state (a restart's catch-up starts from it). The
        // cancelled pump returns the stream as its task winds down, so wait for it, up to two seconds.
        let slot = Arc::clone(&self.stream);
        self.run(move |_| async move {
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
            Ok(())
        })
        .await?;

        // Ask the pool runner to finish; the session file is already
        // written but for its save date, which Pyrogram stamps on stop.
        if !updates_only {
            let _ = self.session.save();
            self.handle.quit();
        }
        Ok(())
    }
}
