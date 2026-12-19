use super::*;

#[pymethods]
impl PyClient {
    /// The discussion-group copy of a channel post (where its comments
    /// thread starts), as `message` JSON.
    #[pyo3(signature = (chat_id, message_id))]
    async fn get_discussion_message(&self, chat_id: i64, message_id: i32) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::messages::DiscussionMessage::Message(reply) = ctx
                .invoke(&tl::functions::messages::GetDiscussionMessage {
                    peer: peer_ref.into(),
                    msg_id: message_id,
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            let message = reply
                .messages
                .first()
                .ok_or_else(|| err_payload("other", "the reply carried no discussion message"))?;
            Ok(raw_message_json(message, &reply.users, &reply.chats).to_string())
        })
        .await
    }
}
