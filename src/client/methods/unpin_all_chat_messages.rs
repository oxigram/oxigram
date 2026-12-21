use super::*;

#[pymethods]
impl PyClient {
    /// Unpin every message in a chat, or in one forum topic of it. Telegram
    /// unpins a long list in batches, so the request repeats until nothing
    /// is left.
    #[pyo3(signature = (chat_id, message_thread_id = None))]
    async fn unpin_all_chat_messages(
        &self,
        chat_id: i64,
        message_thread_id: Option<i32>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            loop {
                let tl::enums::messages::AffectedHistory::History(affected) = ctx
                    .invoke(&tl::functions::messages::UnpinAllMessages {
                        peer: peer_ref.into(),
                        saved_peer_id: None,
                        top_msg_id: message_thread_id,
                    })
                    .await?;
                if affected.offset <= 0 {
                    return Ok(());
                }
            }
        })
        .await
    }
}
