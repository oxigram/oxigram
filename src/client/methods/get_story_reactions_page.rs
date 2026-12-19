use super::*;

#[pymethods]
impl PyClient {
    /// One page of who reacted to a story (one reaction only, with
    /// `reaction`), as `{"count", "interactions", "next_offset"}`;
    /// the next page starts at `next_offset`.
    #[pyo3(signature = (chat_id, story_id, reaction: "dict[str, Any] | None" = None, forwards_first = false, offset = None, limit = 100))]
    async fn get_story_reactions_page(
        &self,
        chat_id: i64,
        story_id: i32,
        reaction: Option<Arg<ReactionArg>>,
        forwards_first: bool,
        offset: Option<String>,
        limit: i32,
    ) -> PyResult<Schema> {
        let reaction = reaction.map(|Arg(reaction)| reaction.into_tl());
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
            Ok(story_reactions_page_json(&page).into())
        })
        .await
    }
}
