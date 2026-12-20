use super::*;

#[pymethods]
impl PyClient {
    /// The bot's command list for a scope and language, as a list of
    /// `{"command", "description", "is_ephemeral"}`.
    #[pyo3(signature = (scope: "dict[str, Any]", language_code = String::new()))]
    async fn get_bot_commands(
        &self,
        scope: Arg<CommandScopeArg>,
        language_code: String,
    ) -> PyResult<Schema> {
        let Arg(scope) = scope;
        self.run(move |ctx| async move {
            let commands = ctx
                .invoke(&tl::functions::bots::GetBotCommands {
                    scope: command_scope(&ctx, scope).await?,
                    lang_code: language_code,
                })
                .await?;
            let commands: Vec<Value> = commands
                .into_iter()
                .map(|tl::enums::BotCommand::Command(command)| {
                    json!({
                        "command": command.command,
                        "description": command.description,
                        "is_ephemeral": command.ephemeral,
                    })
                })
                .collect();
            Ok(Value::from(commands).into())
        })
        .await
    }
}
