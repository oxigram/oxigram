use super::*;

#[pymethods]
impl PyClient {
    /// The t.me link of a public story.
    #[pyo3(signature = (chat_id, story_id))]
    async fn export_story_link(&self, chat_id: i64, story_id: i32) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::ExportedStoryLink::Link(link) = ctx
                .invoke(&tl::functions::stories::ExportStoryLink {
                    peer: peer_ref.into(),
                    id: story_id,
                })
                .await?;
            Ok(link.link)
        })
        .await
    }
}
