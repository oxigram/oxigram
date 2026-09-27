//! `PyClient::pin_chat_message` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Pin a message in a chat.
    #[pyo3(signature = (chat_id, message_id, both_sides = false, silent = false))]
    async fn pin_chat_message(
        &self,
        chat_id: i64,
        message_id: i32,
        both_sides: bool,
        silent: bool,
    ) -> PyResult<()> {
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
                // Pins are visible to everyone by default; `both_sides` only
                // matters for channel comments and has no TL counterpart here.
                let _ = both_sides;
                let updates = client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: false,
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
