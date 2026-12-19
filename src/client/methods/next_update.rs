use super::*;

#[pymethods]
impl PyClient {
    /// Wait for the next update and return its envelope as a dict (built
    /// directly, not via JSON), or `None` once `stop()` has been called.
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

        // The guard returns the stream to its slot on every exit path,
        // including a cancelled await.
        let guard = StreamGuard::new(Arc::clone(&self.stream), stream);

        let value = self
            .run(move |ctx| async move {
                let mut guard = guard;
                // Borrow, never move, the stream so the guard keeps owning it.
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
                                    // Short-sent replies carry no peers, so
                                    // cache this message's chat and sender.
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
