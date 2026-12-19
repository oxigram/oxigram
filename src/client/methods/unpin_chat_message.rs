//! `PyClient::unpin_chat_message` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Unpin one message.
    #[pyo3(signature = (chat_id, message_id = 0))]
    async fn unpin_chat_message(&self, chat_id: i64, message_id: i32) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<PeerRefs> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let updates = client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent: false,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: true,
                        pm_oneside: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(ingest_updates(&client, &session, &peers_full, &updates).await)
            })
            .await
            .map_err(native_task_panic)?;

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }
}
