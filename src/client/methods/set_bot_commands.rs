use super::*;

#[pymethods]
impl PyClient {
    /// Set the bot's command list (`[{"command", "description"}]`) for a
    /// scope and language.
    #[pyo3(signature = (commands: "list[dict[str, Any]]", scope: "dict[str, Any]", language_code = String::new()))]
    async fn set_bot_commands(
        &self,
        commands: Arg<Vec<BotCommandArg>>,
        scope: Arg<CommandScopeArg>,
        language_code: String,
    ) -> PyResult<bool> {
        let Arg(scope) = scope;
        self.run(move |ctx| async move {
            let commands = commands.0.into_iter().map(BotCommandArg::into_tl).collect();
            ctx.invoke(&tl::functions::bots::SetBotCommands {
                scope: command_scope(&ctx, scope).await?,
                lang_code: language_code,
                commands,
            })
            .await
        })
        .await
    }
}
