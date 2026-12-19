use super::*;

#[pymethods]
impl PyClient {
    /// Delete a story album (its stories stay).
    #[pyo3(signature = (chat_id, album_id))]
    async fn delete_story_album(&self, chat_id: i64, album_id: i32) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::DeleteAlbum {
                peer: peer_ref.into(),
                album_id,
            })
            .await
        })
        .await
    }
}
