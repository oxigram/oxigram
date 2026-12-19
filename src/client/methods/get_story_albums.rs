use super::*;

#[pymethods]
impl PyClient {
    /// A chat's story albums, as a JSON list of schema `story_album`.
    #[pyo3(signature = (chat_id))]
    async fn get_story_albums(&self, chat_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::stories::GetAlbums {
                    peer: peer_ref.into(),
                    hash: 0,
                })
                .await?;
            Ok(story_albums_json(&reply).to_string())
        })
        .await
    }
}
