use super::*;

#[pymethods]
impl PyClient {
    /// Count a view of stories the account watched (one call per story
    /// shown, as Telegram's apps do).
    #[pyo3(signature = (chat_id, story_ids))]
    async fn increment_story_views(&self, chat_id: i64, story_ids: Vec<i32>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::IncrementStoryViews {
                peer: peer_ref.into(),
                id: story_ids,
            })
            .await
        })
        .await
    }
}
