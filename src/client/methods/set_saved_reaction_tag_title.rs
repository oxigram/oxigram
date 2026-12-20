use super::*;

#[pymethods]
impl PyClient {
    /// Name the Saved Messages tag of `reaction` (`{"emoji"}` or
    /// `{"custom_emoji_id"}`) `title`, or remove its name when `None`
    /// (`messages.updateSavedReactionTag`).
    #[pyo3(signature = (reaction: "dict[str, Any]", title = None))]
    async fn set_saved_reaction_tag_title(
        &self,
        reaction: Arg<ReactionArg>,
        title: Option<String>,
    ) -> PyResult<bool> {
        let Arg(reaction) = reaction;
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::UpdateSavedReactionTag {
                reaction: reaction.into_tl(),
                title,
            })
            .await
        })
        .await
    }
}
