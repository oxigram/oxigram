//! `PyClient::next_update` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Block until the next update arrives.
    ///
    /// Returns its schema envelope as a **dict** — the direct-dict hot
    /// path: the exact schema v1 the JSON strings carry, built straight as
    /// Python objects instead of serialize-then-parse (the boundary stays
    /// JSON text for every cold path, so a future daemon-mode core can
    /// serve both from one converter). Returns `None` once `stop()` has
    /// been called. A Python-side cancellation of the awaiting coroutine
    /// drops the spawned task's awaiter; the task itself still ends
    /// promptly (the `stop()` oneshot or the next update) and the
    /// `StreamGuard` returns the stream either way.
    async fn next_update(&self) -> PyResult<Option<Py<PyAny>>> {
        let stream = self.take_stream("start_updates() must be called before next_update()")?;
        let (tx, rx) = oneshot::channel();

        {
            let mut slot = self.cancel_slot.lock().unwrap();
            if self.stopped.load(Ordering::SeqCst) {
                self.put_stream(stream);
                return Ok(None);
            }
            *slot = Some(tx);
        }

        // The guard owns the stream for the duration of the call and returns
        // it to the slot on every exit path — including a drop mid-flight.
        let guard = StreamGuard::new(Arc::clone(&self.stream), stream);

        let value = self
            .run(move |ctx| async move {
                let mut guard = guard;
                // Borrow the stream out of the guard (never move it): the
                // guard keeps owning it, so a drop at any await point still
                // returns it to the slot.
                let stream = guard
                    .stream
                    .as_mut()
                    .expect("the guard carries the stream");
                tokio::select! {
                    _ = rx => Ok(None),
                    outcome = async {
                        match stream.next().await {
                            Ok(update) => {
                                if let Update::NewMessage(message) | Update::MessageEdited(message) =
                                    &update
                                {
                                    // Full chat + sender peers ride along
                                    // with every message update; keeping
                                    // them makes private-chat replies
                                    // self-contained (short-sent replies
                                    // carry no peer list of their own).
                                    ctx.remember_message_peers(message).await;
                                }
                                Ok(Some(update_json(&update)))
                            }
                            Err(e) => Err(invocation_payload(&e)),
                        }
                    } => outcome,
                }
            })
            .await?;

        value
            .map(|v| Python::attach(|py| value_to_pyobject(py, &v)))
            .transpose()
    }
}
