use super::*;

#[pymethods]
impl PyClient {
    /// Answer a guest query with an inline result descriptor (see
    /// `inline_results`), sending it in the chat the bot was summoned to
    /// (`messages.setBotGuestChatResult`); returns the sent message's
    /// inline message id.
    #[pyo3(signature = (guest_query_id, result: "dict[str, Any]"))]
    async fn answer_guest_query(
        &self,
        guest_query_id: i64,
        result: Arg<InlineResultArg>,
    ) -> PyResult<String> {
        let spec = ResultSpec::new(result.0)?;
        self.run(move |ctx| async move {
            let result = spec.resolve(&ctx.session).await?;
            let sent = ctx
                .invoke(&tl::functions::messages::SetBotGuestChatResult {
                    query_id: guest_query_id,
                    result,
                })
                .await?;
            Ok(pack_inline_message_id(&sent))
        })
        .await
    }
}
