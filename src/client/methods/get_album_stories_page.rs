use super::*;

#[pymethods]
impl PyClient {
    /// One page of the stories in an album, in the album's order, as
    /// `{"count", "stories"}` JSON; the next page starts at `offset` (a
    /// position in the album).
    #[pyo3(signature = (chat_id, album_id, offset = 0, limit = 100))]
    async fn get_album_stories_page(
        &self,
        chat_id: i64,
        album_id: i32,
        offset: i32,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::stories::GetAlbumStories {
                    peer: peer_ref.into(),
                    album_id,
                    offset,
                    limit,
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
