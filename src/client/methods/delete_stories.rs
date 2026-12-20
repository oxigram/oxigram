use super::*;

#[pymethods]
impl PyClient {
    /// Delete stories; returns the ids that were deleted. With
    /// `business_connection_id`, a business account's stories, deleted
    /// through the connection (`chat_id` is then ignored).
    #[pyo3(signature = (chat_id, story_ids, business_connection_id = None))]
    async fn delete_stories(
        &self,
        chat_id: i64,
        story_ids: Vec<i32>,
        business_connection_id: Option<String>,
    ) -> PyResult<Vec<i32>> {
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let peer_ref = match business {
                Some(connection_id) => ctx.business_owner(connection_id).await?,
                None => ctx.peer_ref(chat_id).await?,
            };
            ctx.invoke_as(
                business,
                tl::functions::stories::DeleteStories {
                    peer: peer_ref.into(),
                    id: story_ids,
                },
            )
            .await
        })
        .await
    }
}
