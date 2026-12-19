use super::*;

#[pymethods]
impl PyClient {
    /// Answer a web app query with an inline result descriptor (see
    /// `inline_results`); returns the sent message's inline message id, if
    /// any.
    #[pyo3(signature = (web_app_query_id, result: "dict[str, Any]"))]
    async fn answer_web_app_query(
        &self,
        web_app_query_id: String,
        result: Arg<InlineResultArg>,
    ) -> PyResult<Option<String>> {
        let spec = ResultSpec::new(result.0)?;
        self.run(move |ctx| async move {
            let result = spec.resolve(&ctx.session).await?;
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
