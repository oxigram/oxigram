use super::*;

#[pymethods]
impl PyClient {
    /// Delete stories; returns the ids that were deleted.
    #[pyo3(signature = (chat_id, story_ids))]
    async fn delete_stories(&self, chat_id: i64, story_ids: Vec<i32>) -> PyResult<Vec<i32>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::DeleteStories {
                peer: peer_ref.into(),
                id: story_ids,
            })
            .await
        })
        .await
    }
}
