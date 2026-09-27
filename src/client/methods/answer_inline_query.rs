//! `PyClient::answer_inline_query` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Answer an inline query with a list of article results (JSON):
    /// `[{"title", "description"?, "message_text", "parse_mode"?}]`.
    #[pyo3(signature = (
        query_id,
        results_json,
        cache_time = 5,
        is_personal = false,
        next_offset = None,
        switch_pm_text = None,
        switch_pm_param = None
    ))]
    #[allow(clippy::too_many_arguments)]
    async fn answer_inline_query(
        &self,
        query_id: i64,
        results_json: String,
        cache_time: i64,
        is_personal: bool,
        next_offset: Option<String>,
        switch_pm_text: Option<String>,
        switch_pm_param: Option<String>,
    ) -> PyResult<()> {
        let client = self.client.clone();

        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                let items: Vec<Value> = serde_json::from_str(&results_json)
                    .map_err(|e| err_payload("config", format!("invalid inline results: {e}")))?;

                let mut results = Vec::with_capacity(items.len());
                for item in items {
                    let title = item.get("title").and_then(Value::as_str).unwrap_or("");
                    let text = item
                        .get("message_text")
                        .and_then(Value::as_str)
                        .unwrap_or("");
                    let parse_mode = item
                        .get("parse_mode")
                        .and_then(Value::as_str)
                        .unwrap_or("none");
                    let input = match parse_mode {
                        "html" => InputMessage::new().html(text),
                        "markdown" => InputMessage::new().markdown(text),
                        _ => InputMessage::new().text(text),
                    };
                    let mut article = Article::new(title, input);
                    if let Some(description) = item.get("description").and_then(Value::as_str) {
                        article = article.description(description);
                    }
                    results.push(tl::enums::InputBotInlineResult::Result(article.raw));
                }

                let switch_pm = match (switch_pm_text, switch_pm_param) {
                    (Some(text), Some(start_param)) => Some(tl::enums::InlineBotSwitchPm::Pm(
                        tl::types::InlineBotSwitchPm { text, start_param },
                    )),
                    _ => None,
                };

                client
                    .invoke(&tl::functions::messages::SetInlineBotResults {
                        gallery: false,
                        private: is_personal,
                        query_id,
                        results,
                        cache_time: cache_time as i32,
                        next_offset,
                        switch_pm,
                        switch_webview: None,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
            .await
            .map_err(native_task_panic)?
            .map_err(to_py_err)
    }
}
