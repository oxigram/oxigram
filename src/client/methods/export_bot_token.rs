use super::*;

#[pymethods]
impl PyClient {
    /// The token of a bot the account manages (`bots.exportBotToken`); with
    /// `revoke`, the current token stops working and a new one is made.
    #[pyo3(signature = (user_id, revoke))]
    async fn export_bot_token(&self, user_id: i64, revoke: bool) -> PyResult<String> {
        self.run(move |ctx| async move {
            let bot = ctx.peer_ref(user_id).await?;
            let tl::enums::bots::ExportedBotToken::Token(token) = ctx
                .invoke(&tl::functions::bots::ExportBotToken {
                    bot: bot.into(),
                    revoke,
                })
                .await?;
            Ok(token.token)
        })
        .await
    }
}
