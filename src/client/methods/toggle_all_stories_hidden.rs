use super::*;

#[pymethods]
impl PyClient {
    /// Hide the whole story list from the chat list, or show it again.
    #[pyo3(signature = (hidden))]
    async fn toggle_all_stories_hidden(&self, hidden: bool) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stories::ToggleAllStoriesHidden { hidden })
                .await
        })
        .await
    }
}
