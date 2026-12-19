use super::*;

#[pymethods]
impl PyClient {
    /// Mark a chat's stories up to `max_id` as seen; returns the ids that
    /// were newly marked.
    #[pyo3(signature = (chat_id, max_id))]
    async fn read_stories(&self, chat_id: i64, max_id: i32) -> PyResult<Vec<i32>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::stories::ReadStories {
                peer: peer_ref.into(),
                max_id,
            })
            .await
        })
        .await
    }
}
