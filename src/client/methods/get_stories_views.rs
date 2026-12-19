use super::*;

#[pymethods]
impl PyClient {
    /// The current view counts of some stories, as a JSON list of schema
    /// `story_views` in the order asked.
    #[pyo3(signature = (chat_id, story_ids))]
    async fn get_stories_views(&self, chat_id: i64, story_ids: Vec<i32>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::stories::GetStoriesViews {
                    peer: peer_ref.into(),
                    id: story_ids,
                })
                .await?;
            let tl::enums::stories::StoryViews::Views(views) = &reply;
            ctx.ingest_wire(views.users.clone(), Vec::new()).await;
            Ok(stories_views_json(&reply).to_string())
        })
        .await
    }
}
