use super::*;

#[pymethods]
impl PyClient {
    /// Set the account's reactions on a message: `reactions` lists
    /// them (`{"emoji"}` or `{"custom_emoji_id"}`), and none (or an empty
    /// list) retracts ours. Returns `True` on success.
    #[pyo3(signature = (chat_id, message_id, reactions: "list[dict[str, Any]] | None" = None, big = false, add_to_recent = false))]
    async fn send_reaction(
        &self,
        chat_id: i64,
        message_id: i32,
        reactions: Option<Arg<Vec<ReactionArg>>>,
        big: bool,
        add_to_recent: bool,
    ) -> PyResult<bool> {
        let reactions = tl_reactions(reactions);
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::SendReaction {
                    big,
                    add_to_recent,
                    peer: peer_ref.into(),
                    msg_id: message_id,
                    reaction: (!reactions.is_empty()).then_some(reactions),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            ctx.ingest_updates(&updates).await;
            Ok(true)
        })
        .await
    }
}
