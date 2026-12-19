use super::*;

#[pymethods]
impl PyClient {
    /// One page of the stories of every chat the account follows (with
    /// `hidden`, of the chats whose stories it hid), as `{"state",
    /// "has_more", "count", "chats", "stealth_mode"}` JSON. The next page
    /// passes `next` with the previous `state`.
    #[pyo3(signature = (hidden = false, next = false, state = None))]
    async fn get_all_stories_page(
        &self,
        hidden: bool,
        next: bool,
        state: Option<String>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::stories::GetAllStories {
                    next,
                    hidden,
                    state,
                })
                .await?;
            if let tl::enums::stories::AllStories::Stories(page) = &reply {
                ctx.ingest_wire(page.users.clone(), page.chats.clone())
                    .await;
            }
            Ok(all_stories_json(&reply).to_string())
        })
        .await
    }
}
