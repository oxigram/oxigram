use super::*;

#[pymethods]
impl PyClient {
    /// Hide a chat's stories from the story list (into the hidden ones),
    /// or show them again.
    #[pyo3(signature = (chat_id, hidden))]
    async fn toggle_peer_stories_hidden(&self, chat_id: i64, hidden: bool) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::TogglePeerStoriesHidden {
                peer: peer_ref.into(),
                hidden,
            })
            .await
        })
        .await
    }
}
