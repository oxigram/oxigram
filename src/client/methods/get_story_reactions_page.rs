use super::*;

#[pymethods]
impl PyClient {
    /// One page of who reacted to a story (one reaction only, with
    /// `reaction_json`), as `{"count", "interactions", "next_offset"}`
    /// JSON; the next page starts at `next_offset`.
    #[pyo3(signature = (chat_id, story_id, reaction_json = None, forwards_first = false, offset = None, limit = 100))]
    async fn get_story_reactions_page(
        &self,
        chat_id: i64,
        story_id: i32,
        reaction_json: Option<String>,
        forwards_first: bool,
        offset: Option<String>,
        limit: i32,
    ) -> PyResult<String> {
        let reaction = match reaction_json.as_deref() {
            Some(text) => Some(reaction_from_json(Some(text))?),
            None => None,
        };
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::stories::GetStoryReactionsList {
                    forwards_first,
                    peer: peer_ref.into(),
                    id: story_id,
                    reaction,
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::stories::StoryReactionsList::List(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(story_reactions_page_json(&page).to_string())
        })
        .await
    }
}
