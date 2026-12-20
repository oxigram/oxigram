use super::*;

#[pymethods]
impl PyClient {
    /// The reaction tags of the account's Saved Messages, or of the ones
    /// from `chat_id`, as a list of schema `saved_reaction_tag`
    /// (`messages.getSavedReactionTags`).
    #[pyo3(signature = (chat_id = None))]
    async fn get_saved_reaction_tags(&self, chat_id: Option<i64>) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = match chat_id {
                Some(chat_id) => Some(ctx.peer_ref(chat_id).await?.into()),
                None => None,
            };
            let tags = ctx
                .invoke(&tl::functions::messages::GetSavedReactionTags { peer, hash: 0 })
                .await?;
            Ok(saved_reaction_tags_json(&tags).into())
        })
        .await
    }
}
