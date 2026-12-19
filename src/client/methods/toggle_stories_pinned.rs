use super::*;

#[pymethods]
impl PyClient {
    /// Keep stories on the profile after they expire (`pinned`), or stop
    /// keeping them; returns the ids that changed.
    #[pyo3(signature = (chat_id, story_ids, pinned))]
    async fn toggle_stories_pinned(
        &self,
        chat_id: i64,
        story_ids: Vec<i32>,
        pinned: bool,
    ) -> PyResult<Vec<i32>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::TogglePinned {
                peer: peer_ref.into(),
                id: story_ids,
                pinned,
            })
            .await
        })
        .await
    }
}
