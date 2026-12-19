use super::*;

#[pymethods]
impl PyClient {
    /// Create a story album holding some of a chat's profile stories, as
    /// schema `story_album` JSON.
    #[pyo3(signature = (chat_id, title, story_ids))]
    async fn create_story_album(
        &self,
        chat_id: i64,
        title: String,
        story_ids: Vec<i32>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let album = ctx
                .invoke(&tl::functions::stories::CreateAlbum {
                    peer: peer_ref.into(),
                    title,
                    stories: story_ids,
                })
                .await?;
            Ok(story_album_json(&album).to_string())
        })
        .await
    }
}
