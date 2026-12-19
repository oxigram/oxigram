use super::*;

#[pymethods]
impl PyClient {
    /// Wait for the next update and return its envelope as a dict (built
    /// directly, not via JSON), or `None` once `stop()` has been called.
    ///
    /// With `with_raw`, the envelope also carries the update as raw TL for
    /// raw handlers: `raw` (the serialized update) and `users`/`chats` (the
    /// serialized peers it arrived with). Without it those keys are absent
    /// and nothing is re-serialized.
    #[pyo3(signature = (with_raw = true))]
    async fn next_update(&self, with_raw: bool) -> PyResult<Option<Py<PyAny>>> {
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

        let outcome = self
            .run(move |ctx| async move {
                let mut guard = guard;
                // Borrow, never move, the stream so the guard keeps owning it.
                let stream = guard.stream.as_mut().expect("the guard carries the stream");
                tokio::select! {
                    _ = rx => Ok(None),
                    outcome = async {
                        let (raw, state, peers) =
                            stream.next_raw().await.map_err(|e| invocation_payload(&e))?;
                        // Cache the peers this update came with.
                        let seen: Vec<Peer> = peers.iter().map(|(_, peer)| peer.clone()).collect();
                        ctx.remember_peers(&seen).await;
                        let (users, chats) = peer_map_lists(&peers);
                        let _ = ctx.session.record_peers(&users, &chats);
                        let raw_bytes = with_raw.then(|| raw.to_bytes());
                        let update = Update::from_raw(&ctx.client, raw, state, peers);
                        if let Update::NewMessage(message) | Update::MessageEdited(message) =
                            &update
                        {
                            // Short updates arrive with no peers: cache the
                            // chat and sender the message resolved.
                            ctx.remember_message_peers(message).await;
                        }
                        let envelope = update_json(&update, &users, &chats);
                        let raw = raw_bytes.map(|raw| {
                            let users: Vec<Vec<u8>> = users.iter().map(|u| u.to_bytes()).collect();
                            let chats: Vec<Vec<u8>> = chats.iter().map(|c| c.to_bytes()).collect();
                            (raw, users, chats)
                        });
                        Ok(Some((envelope, raw)))
                    } => outcome,
                }
            })
            .await?;

        outcome
            .map(|(envelope, raw)| {
                Python::attach(|py| {
                    let dict = value_to_pyobject(py, &envelope)?;
                    if let Some((raw, users, chats)) = raw {
                        let bound = dict.bind(py).cast::<PyDict>()?;
                        bound.set_item("raw", PyBytes::new(py, &raw))?;
                        let users: Vec<_> = users.iter().map(|u| PyBytes::new(py, u)).collect();
                        let chats: Vec<_> = chats.iter().map(|c| PyBytes::new(py, c)).collect();
                        bound.set_item("users", users)?;
                        bound.set_item("chats", chats)?;
                    }
                    Ok(dict)
                })
            })
            .transpose()
    }
}
