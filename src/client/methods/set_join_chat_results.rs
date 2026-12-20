use super::*;

#[pymethods]
impl PyClient {
    /// Answer a join request query (`bots.setJoinChatResults`): `result` is
    /// `"approve"`, `"decline"` or `"queue"`, or with `web_app_url` the
    /// user is shown that Mini App first.
    #[pyo3(signature = (query_id, result = None, web_app_url = None))]
    async fn set_join_chat_results(
        &self,
        query_id: i64,
        result: Option<String>,
        web_app_url: Option<String>,
    ) -> PyResult<bool> {
        let result = match (result.as_deref(), web_app_url) {
            (_, Some(url)) => {
                tl::enums::JoinChatBotResult::WebView(tl::types::JoinChatBotResultWebView { url })
            }
            (Some("approve"), None) => tl::enums::JoinChatBotResult::Approved,
            (Some("decline"), None) => tl::enums::JoinChatBotResult::Declined,
            (Some("queue"), None) => tl::enums::JoinChatBotResult::Queued,
            (other, None) => {
                return Err(config_err(format!("unknown join request result {other:?}")));
            }
        };
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::bots::SetJoinChatResults { query_id, result })
                .await
        })
        .await
    }
}
