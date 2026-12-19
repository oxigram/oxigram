use super::*;

#[pymethods]
impl PyClient {
    /// One page of public stories with a hashtag or cashtag (in one chat
    /// only, with `chat_id`), as `{"count", "stories", "next_offset"}` JSON;
    /// the next page starts at `next_offset`.
    #[pyo3(signature = (hashtag = None, chat_id = None, offset = String::new(), limit = 100))]
    async fn search_stories_page(
        &self,
        hashtag: Option<String>,
        chat_id: Option<i64>,
        offset: String,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer = match chat_id {
                Some(chat_id) => Some(ctx.peer_ref(chat_id).await?.into()),
                None => None,
            };
            let page = ctx
                .invoke(&tl::functions::stories::SearchPosts {
                    hashtag,
                    area: None,
                    peer,
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::stories::FoundStories::Stories(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(found_stories_json(&page).to_string())
        })
        .await
    }
}
