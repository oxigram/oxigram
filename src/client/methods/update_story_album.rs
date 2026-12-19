use super::*;

#[pymethods]
impl PyClient {
    /// Rename a story album, remove and add stories, or set their order;
    /// what is left `None` stays. Returns the album as schema
    /// `story_album` JSON.
    #[pyo3(signature = (chat_id, album_id, title = None, delete_story_ids = None, add_story_ids = None, order = None))]
    #[allow(clippy::too_many_arguments)]
    async fn update_story_album(
        &self,
        chat_id: i64,
        album_id: i32,
        title: Option<String>,
        delete_story_ids: Option<Vec<i32>>,
        add_story_ids: Option<Vec<i32>>,
        order: Option<Vec<i32>>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let album = ctx
                .invoke(&tl::functions::stories::UpdateAlbum {
                    peer: peer_ref.into(),
                    album_id,
                    title,
                    delete_stories: delete_story_ids,
                    add_stories: add_story_ids,
                    order,
                })
                .await?;
            Ok(story_album_json(&album).to_string())
        })
        .await
    }
}
