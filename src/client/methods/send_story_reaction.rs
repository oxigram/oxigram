use super::*;

#[pymethods]
impl PyClient {
    /// React to a story (`reaction` `{"emoji"}` or
    /// `{"custom_emoji_id"}`), or take the reaction back (`None`).
    #[pyo3(signature = (chat_id, story_id, reaction: "dict[str, Any] | None" = None, add_to_recent = true))]
    async fn send_story_reaction(
        &self,
        chat_id: i64,
        story_id: i32,
        reaction: Option<Arg<ReactionArg>>,
        add_to_recent: bool,
    ) -> PyResult<()> {
        let reaction = reaction.map_or(tl::enums::Reaction::Empty, |Arg(reaction)| {
            reaction.into_tl()
        });
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::stories::SendReaction {
                add_to_recent,
                peer: peer_ref.into(),
                story_id,
                reaction,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
