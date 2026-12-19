use super::*;

#[pymethods]
impl PyClient {
    /// Answer a web app query with an inline result descriptor (see
    /// `inline_results`); returns the sent message's inline message id, if
    /// any.
    #[pyo3(signature = (web_app_query_id, result_json))]
    async fn answer_web_app_query(
        &self,
        web_app_query_id: String,
        result_json: String,
    ) -> PyResult<Option<String>> {
        let item: Value = serde_json::from_str(&result_json)
            .map_err(|e| config_err(format!("invalid inline result: {e}")))?;
        let spec = ResultSpec::parse(item)?;
        self.run(move |ctx| async move {
            let entities = resolve_mention_entities(&ctx.session, spec.entities).await;
            let result = inline_result(&spec.item, entities, spec.reply_markup)?;
            let tl::enums::WebViewMessageSent::Sent(sent) = ctx
                .invoke(&tl::functions::messages::SendWebViewResultMessage {
                    bot_query_id: web_app_query_id,
                    result,
                })
                .await?;
            Ok(sent.msg_id.as_ref().map(pack_inline_message_id))
        })
        .await
    }
}
