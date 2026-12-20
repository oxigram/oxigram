use super::*;

#[pymethods]
impl PyClient {
    /// The last `limit` messages of the personal channel a user shows on
    /// their profile (`messages.getPersonalChannelHistory`), newest first,
    /// as a list of `message`.
    #[pyo3(signature = (user_id, limit))]
    async fn get_personal_channel_history(&self, user_id: i64, limit: i32) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let user_ref = ctx.peer_ref(user_id).await?;
            let reply = ctx
                .invoke(&tl::functions::messages::GetPersonalChannelHistory {
                    user_id: user_ref.into(),
                    limit,
                    max_id: 0,
                    min_id: 0,
                    hash: 0,
                })
                .await?;
            let (messages, users, chats) = messages_envelope_parts(&reply);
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
