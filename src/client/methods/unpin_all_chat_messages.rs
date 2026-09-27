//! `PyClient::unpin_all_chat_messages` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Unpin every message in a chat.
    async fn unpin_all_chat_messages(&self, chat_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<()> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                // `messages.unpinAllMessages` returns a bare `Bool` — no
                // peer lists ride along.
                client
                    .invoke(&tl::functions::messages::UnpinAllMessages {
                        peer: peer_ref.into(),
                        saved_peer_id: None,
                        top_msg_id: None,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err)
    }
}
