use super::*;

#[pymethods]
impl PyClient {
    /// Report stories. Telegram answers with the options to choose from
    /// (call again with the chosen `option`), a request for a comment
    /// (`message`), or that the report is done; as schema `report_result`
    /// JSON.
    #[pyo3(signature = (chat_id, story_ids, option = Vec::new(), message = String::new()))]
    async fn report_stories(
        &self,
        chat_id: i64,
        story_ids: Vec<i32>,
        option: Vec<u8>,
        message: String,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let result = ctx
                .invoke(&tl::functions::stories::Report {
                    peer: peer_ref.into(),
                    id: story_ids,
                    option,
                    message,
                })
                .await?;
            Ok(report_result_json(&result).to_string())
        })
        .await
    }
}
