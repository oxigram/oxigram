use super::*;

#[pymethods]
impl PyClient {
    /// A page of up to `limit` of who reacted to a message, only with
    /// `reaction` when given, from `offset` (none for the first page), as
    /// `{"count", "reactors", "next_offset"}` (`messages.getMessageReactionsList`).
    #[pyo3(signature = (chat_id, message_id, reaction: "dict[str, Any] | None" = None, offset = None, limit = 100))]
    async fn get_message_reactors(
        &self,
        chat_id: i64,
        message_id: i32,
        reaction: Option<Arg<ReactionArg>>,
        offset: Option<String>,
        limit: i32,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let list = ctx
                .invoke(&tl::functions::messages::GetMessageReactionsList {
                    peer: peer.into(),
                    id: message_id,
                    reaction: reaction.map(|Arg(reaction)| reaction.into_tl()),
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::messages::MessageReactionsList::List(reply) = &list;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(message_reactors_json(&list).into())
        })
        .await
    }
}
