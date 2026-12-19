use super::*;

#[pymethods]
impl PyClient {
    /// One page of the replies to a message (a channel post's comments) as
    /// `{"count", "messages"}` JSON, newest first, skipping `offset`.
    #[pyo3(signature = (chat_id, message_id, offset = 0, limit = 100))]
    async fn get_discussion_replies(
        &self,
        chat_id: i64,
        message_id: i32,
        offset: i32,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let res = ctx
                .invoke(&tl::functions::messages::GetReplies {
                    peer: peer_ref.into(),
                    msg_id: message_id,
                    offset_id: 0,
                    offset_date: 0,
                    add_offset: offset,
                    limit,
                    max_id: 0,
                    min_id: 0,
                    hash: 0,
                })
                .await?;
            let (_, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            Ok(messages_page_json(&res).to_string())
        })
        .await
    }
}
