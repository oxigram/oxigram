//! `PyClient::unpin_all_chat_messages` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Unpin every message in a chat.
    async fn unpin_all_chat_messages(&self, chat_id: i64) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            // `messages.unpinAllMessages` returns a bare `Bool` — no peer
            // lists ride along.
            ctx.client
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
    }
}
