use super::*;

#[pymethods]
impl PyClient {
    /// One page of who saw one of the account's stories (and who forwarded
    /// or reposted it), as `{"count", "views_count", "forwards_count",
    /// "reactions_count", "interactions", "next_offset"}` JSON. `query`
    /// filters by name; the next page starts at `next_offset`.
    #[pyo3(signature = (chat_id, story_id, query = None, only_contacts = false, reactions_first = false, forwards_first = false, offset = String::new(), limit = 100))]
    #[allow(clippy::too_many_arguments)]
    async fn get_story_views_page(
        &self,
        chat_id: i64,
        story_id: i32,
        query: Option<String>,
        only_contacts: bool,
        reactions_first: bool,
        forwards_first: bool,
        offset: String,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::stories::GetStoryViewsList {
                    just_contacts: only_contacts,
                    reactions_first,
                    forwards_first,
                    peer: peer_ref.into(),
                    q: query,
                    id: story_id,
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::stories::StoryViewsList::List(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(story_views_page_json(&page).to_string())
        })
        .await
    }
}
