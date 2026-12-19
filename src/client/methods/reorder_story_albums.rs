use super::*;

#[pymethods]
impl PyClient {
    /// Set the order of a chat's story albums.
    #[pyo3(signature = (chat_id, album_ids))]
    async fn reorder_story_albums(&self, chat_id: i64, album_ids: Vec<i32>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::ReorderAlbums {
                peer: peer_ref.into(),
                order: album_ids,
            })
            .await
        })
        .await
    }
}
