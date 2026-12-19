use super::*;

#[pymethods]
impl PyClient {
    /// Show these profile stories first (an empty list unpins them all).
    #[pyo3(signature = (chat_id, story_ids))]
    async fn toggle_stories_pinned_to_top(
        &self,
        chat_id: i64,
        story_ids: Vec<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::TogglePinnedToTop {
                peer: peer_ref.into(),
                id: story_ids,
            })
            .await
        })
        .await
    }
}
