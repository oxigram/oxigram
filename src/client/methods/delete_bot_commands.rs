use super::*;

#[pymethods]
impl PyClient {
    /// Remove the bot's command list for a scope and language.
    #[pyo3(signature = (scope: "dict[str, Any]", language_code = String::new()))]
    async fn delete_bot_commands(
        &self,
        scope: Arg<CommandScopeArg>,
        language_code: String,
    ) -> PyResult<bool> {
        let Arg(scope) = scope;
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::bots::ResetBotCommands {
                scope: command_scope(&ctx, scope).await?,
                lang_code: language_code,
            })
            .await
        })
        .await
    }
}
