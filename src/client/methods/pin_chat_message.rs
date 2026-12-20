use super::*;

#[pymethods]
impl PyClient {
    /// Pin a message in a chat. In private chats it is pinned for both
    /// sides only with `both_sides`. Returns the service message announcing
    /// the pin (schema `message`), or `None` when Telegram sends
    /// none. `business_connection_id` pins in a business account's chat.
    #[pyo3(signature = (chat_id, message_id, disable_notification = false, both_sides = false, business_connection_id = None))]
    async fn pin_chat_message(
        &self,
        chat_id: i64,
        message_id: i32,
        disable_notification: bool,
        both_sides: bool,
        business_connection_id: Option<String>,
    ) -> PyResult<Option<Schema>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let request = tl::functions::messages::UpdatePinnedMessage {
                silent: disable_notification,
                peer: peer_ref.into(),
                id: message_id,
                unpin: false,
                pm_oneside: !both_sides,
            };
            let business = business_connection_id.as_deref();
            let updates = ctx.invoke_as(business, request).await?;
            ctx.ingest_updates(&updates).await;
            Ok(first_new_message_json(&updates).map(|mut message| {
                tag_business(&mut message, business);
                Schema(message)
            }))
        })
        .await
    }
}
