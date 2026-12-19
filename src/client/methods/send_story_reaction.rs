use super::*;

#[pymethods]
impl PyClient {
    /// React to a story (`reaction_json` `{"emoji"}` or
    /// `{"custom_emoji_id"}`), or take the reaction back (`None`).
    #[pyo3(signature = (chat_id, story_id, reaction_json = None, add_to_recent = true))]
    async fn send_story_reaction(
        &self,
        chat_id: i64,
        story_id: i32,
        reaction_json: Option<String>,
        add_to_recent: bool,
    ) -> PyResult<()> {
        let reaction = reaction_from_json(reaction_json.as_deref())?;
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
