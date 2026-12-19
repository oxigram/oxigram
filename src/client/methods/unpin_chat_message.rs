//! `PyClient::unpin_chat_message` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Unpin one message.
    #[pyo3(signature = (chat_id, message_id = 0))]
    async fn unpin_chat_message(&self, chat_id: i64, message_id: i32) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let updates = ctx
                .client
                .invoke(&tl::functions::messages::UpdatePinnedMessage {
                    silent: false,
                    peer: peer_ref.into(),
                    id: message_id,
                    unpin: true,
                    pm_oneside: false,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_updates(&updates).await;
            Ok(())
        })
        .await
    }
}
