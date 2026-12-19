use super::*;

#[pymethods]
impl PyClient {
    /// The id of the latest story of each chat (`None` for none), in the
    /// order asked.
    #[pyo3(signature = (chat_ids))]
    async fn get_stories_max_ids(&self, chat_ids: Vec<i64>) -> PyResult<Vec<Option<i32>>> {
        self.run(move |ctx| async move {
            let mut peers = Vec::with_capacity(chat_ids.len());
            for chat_id in chat_ids {
                peers.push(ctx.peer_ref(chat_id).await?.into());
            }
            let recent = ctx
                .invoke(&tl::functions::stories::GetPeerMaxIds { id: peers })
                .await?;
            Ok(recent
                .into_iter()
                .map(|tl::enums::RecentStory::Story(story)| story.max_id)
                .collect())
        })
        .await
    }
}
