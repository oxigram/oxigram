use super::*;

#[pymethods]
impl PyClient {
    /// Stories of a chat by id, as `{"count", "stories"}` JSON (`stories`
    /// of schema `story`; a deleted one keeps only its id).
    #[pyo3(signature = (chat_id, story_ids))]
    async fn get_stories_by_id(&self, chat_id: i64, story_ids: Vec<i32>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::stories::GetStoriesById {
                    peer: peer_ref.into(),
                    id: story_ids,
                })
                .await?;
            let tl::enums::stories::Stories::Stories(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(stories_page_json(&page, &peer_from_marked(chat_id)).to_string())
        })
        .await
    }
}
