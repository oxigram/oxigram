use super::*;

#[pymethods]
impl PyClient {
    /// One page of a chat's stories kept on its profile, or with `archive`
    /// of every story it posted (own chats only), newest first, as
    /// `{"count", "stories"}` JSON. The next page starts before
    /// `offset_id`.
    #[pyo3(signature = (chat_id, archive = false, offset_id = 0, limit = 100))]
    async fn get_stories_page(
        &self,
        chat_id: i64,
        archive: bool,
        offset_id: i32,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let page = if archive {
                ctx.invoke(&tl::functions::stories::GetStoriesArchive {
                    peer,
                    offset_id,
                    limit,
                })
                .await?
            } else {
                ctx.invoke(&tl::functions::stories::GetPinnedStories {
                    peer,
                    offset_id,
                    limit,
                })
                .await?
            };
            let tl::enums::stories::Stories::Stories(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(stories_page_json(&page, &peer_from_marked(chat_id)).to_string())
        })
        .await
    }
}
