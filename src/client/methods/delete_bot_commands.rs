use super::*;

#[pymethods]
impl PyClient {
    /// Remove the bot's command list for a scope and language.
    #[pyo3(signature = (scope_json, language_code = String::new()))]
    async fn delete_bot_commands(
        &self,
        scope_json: String,
        language_code: String,
    ) -> PyResult<bool> {
        let scope: Value = serde_json::from_str(&scope_json)
            .map_err(|e| config_err(format!("invalid command scope: {e}")))?;
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::bots::ResetBotCommands {
                scope: command_scope(&ctx, &scope).await?,
                lang_code: language_code,
            })
            .await
        })
        .await
    }
}
