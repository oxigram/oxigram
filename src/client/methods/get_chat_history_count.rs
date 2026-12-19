use super::*;

#[pymethods]
impl PyClient {
    /// The number of messages in a chat, read off a one-message
    /// `messages.getHistory` page. A `messages.messages` reply has no count
    /// field, so its page length is used (as Pyrogram does).
    async fn get_chat_history_count(&self, chat_id: i64) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let res = ctx
                .client
                .invoke(&tl::functions::messages::GetHistory {
                    peer: peer_ref.into(),
                    offset_id: 0,
                    offset_date: 0,
                    add_offset: 0,
                    limit: 1,
                    max_id: 0,
                    min_id: 0,
                    hash: 0,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            let (count, users, chats) = match res {
                tl::enums::messages::Messages::Messages(m) => (m.messages.len(), m.users, m.chats),
                tl::enums::messages::Messages::Slice(m) => (m.count as usize, m.users, m.chats),
                tl::enums::messages::Messages::ChannelMessages(m) => {
                    (m.count as usize, m.users, m.chats)
                }
                // Only answers hashed requests; handled for completeness.
                tl::enums::messages::Messages::NotModified(m) => {
                    (m.count as usize, Vec::new(), Vec::new())
                }
            };
            ctx.ingest_wire(users, chats).await;
            Ok(count)
        })
        .await
    }
}
