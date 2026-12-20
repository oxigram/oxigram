use super::*;

#[pymethods]
impl PyClient {
    /// The messages of the quick reply `shortcut_id` (only `message_ids`
    /// when given) as a list of schema `message`
    /// (`messages.getQuickReplyMessages`).
    #[pyo3(signature = (shortcut_id, message_ids = None))]
    async fn get_quick_reply_messages(
        &self,
        shortcut_id: i32,
        message_ids: Option<Vec<i32>>,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let res = ctx
                .invoke(&tl::functions::messages::GetQuickReplyMessages {
                    shortcut_id,
                    id: message_ids,
                    hash: 0,
                })
                .await?;
            let (messages, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            let messages: Vec<Value> = messages
                .iter()
                .map(|message| raw_message_json(message, users, chats))
                .collect();
            Ok(Value::Array(messages).into())
        })
        .await
    }
}
