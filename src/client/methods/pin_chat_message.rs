use super::*;

#[pymethods]
impl PyClient {
    /// Pin a message in a chat. In private chats it is pinned for both
    /// sides only with `both_sides`. Returns the service message announcing
    /// the pin as JSON (schema `message`), or `None` when Telegram sends
    /// none.
    #[pyo3(signature = (chat_id, message_id, disable_notification = false, both_sides = false))]
    async fn pin_chat_message(
        &self,
        chat_id: i64,
        message_id: i32,
        disable_notification: bool,
        both_sides: bool,
    ) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let updates = ctx
                .client
                .invoke(&tl::functions::messages::UpdatePinnedMessage {
                    silent: disable_notification,
                    peer: peer_ref.into(),
                    id: message_id,
                    unpin: false,
                    pm_oneside: !both_sides,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_updates(&updates).await;
            Ok(first_new_message_json(&updates).map(|message| message.to_string()))
        })
        .await
    }
}
