use super::*;

#[pymethods]
impl PyClient {
    /// One page of the Saved Messages that came from `chat_id` as a list
    /// of schema `message`, newest first (`messages.getSavedHistory`); the
    /// Python layer does the paging.
    #[pyo3(signature = (chat_id, limit = 100, offset_id = 0, offset_date = 0))]
    async fn get_saved_history(
        &self,
        chat_id: i64,
        limit: i32,
        offset_id: i32,
        offset_date: i32,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let res = ctx
                .invoke(&tl::functions::messages::GetSavedHistory {
                    parent_peer: None,
                    peer: peer.into(),
                    offset_id,
                    offset_date,
                    add_offset: 0,
                    limit,
                    max_id: 0,
                    min_id: 0,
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
