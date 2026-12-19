//! `PyClient::start_updates` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Begin pumping updates. `catch_up` also processes updates received while offline.
    ///
    /// Kept on grammers' `UpdateStream`: it is the update machinery itself
    /// (gap resolution, ordering, pts state) and it ingests every update's
    /// peer lists into the session on the way — nothing it receives is
    /// dropped before `next_update` sees it.
    async fn start_updates(&self, catch_up: bool) -> PyResult<()> {
        let updates_rx = self
            .updates_rx
            .lock()
            .unwrap()
            .take()
            .ok_or_else(|| config_err("updates were already started for this client"))?;

        let stream = self
            .run(move |ctx| async move {
                ctx.client
                    .stream_updates(
                        updates_rx,
                        UpdatesConfiguration {
                            catch_up,
                            update_queue_limit: Some(100),
                        },
                    )
                    .await
                    .map_err(|e| err_payload("session", e.to_string()))
            })
            .await?;
        self.put_stream(stream);
        Ok(())
    }
}
