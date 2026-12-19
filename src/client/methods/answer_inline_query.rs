//! `PyClient::answer_inline_query` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Answer an inline query with a list of article results (JSON):
    /// `[{"title", "description"?, "id"?, "message_text", "entities"?,
    /// "no_webpage"?}]`, the entities already parsed by the Python layer.
    #[pyo3(signature = (
        query_id,
        results_json,
        cache_time = 300,
        is_gallery = false,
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
        cache_time: i32,
        is_gallery: bool,
        is_personal: bool,
        next_offset: Option<String>,
        switch_pm_text: Option<String>,
        switch_pm_param: Option<String>,
    ) -> PyResult<()> {
        let items: Vec<Value> = serde_json::from_str(&results_json)
            .map_err(|e| config_err(format!("invalid inline results: {e}")))?;
        let items = items
            .into_iter()
            .map(|item| {
                let entities = match item.get("entities") {
                    Some(list) if !list.is_null() => entities_from_json(Some(&list.to_string()))?,
                    _ => Vec::new(),
                };
                Ok((item, entities))
            })
            .collect::<PyResult<Vec<_>>>()?;
        let client = self.client.clone();
        let session = Arc::clone(&self.session);

        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                let mut results = Vec::with_capacity(items.len());
                for (item, entities) in items {
                    let text_field = |name: &str| item.get(name).and_then(Value::as_str);
                    let entities = resolve_mention_entities(&session, entities).await;
                    results.push(tl::enums::InputBotInlineResult::Result(
                        tl::types::InputBotInlineResult {
                            id: text_field("id")
                                .map(str::to_string)
                                .unwrap_or_else(|| generate_random_id().to_string()),
                            r#type: "article".into(),
                            title: Some(text_field("title").unwrap_or_default().to_string()),
                            description: text_field("description").map(str::to_string),
                            url: None,
                            thumb: None,
                            content: None,
                            send_message: tl::enums::InputBotInlineMessage::Text(
                                tl::types::InputBotInlineMessageText {
                                    no_webpage: item
                                        .get("no_webpage")
                                        .and_then(Value::as_bool)
                                        .unwrap_or(false),
                                    invert_media: false,
                                    message: text_field("message_text")
                                        .unwrap_or_default()
                                        .to_string(),
                                    entities,
                                    reply_markup: None,
                                },
                            ),
                        },
                    ));
                }

                let switch_pm = match (switch_pm_text, switch_pm_param) {
                    (Some(text), Some(start_param)) => Some(tl::enums::InlineBotSwitchPm::Pm(
                        tl::types::InlineBotSwitchPm { text, start_param },
                    )),
                    _ => None,
                };

                client
                    .invoke(&tl::functions::messages::SetInlineBotResults {
                        gallery: is_gallery,
                        private: is_personal,
                        query_id,
                        results,
                        cache_time,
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
