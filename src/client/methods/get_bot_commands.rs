use super::*;

#[pymethods]
impl PyClient {
    /// The bot's command list for a scope and language, as a JSON array of
    /// `{"command", "description"}`.
    #[pyo3(signature = (scope_json, language_code = String::new()))]
    async fn get_bot_commands(
        &self,
        scope_json: String,
        language_code: String,
    ) -> PyResult<String> {
        let scope: Value = serde_json::from_str(&scope_json)
            .map_err(|e| config_err(format!("invalid command scope: {e}")))?;
        self.run(move |ctx| async move {
            let commands = ctx
                .invoke(&tl::functions::bots::GetBotCommands {
                    scope: command_scope(&ctx, &scope).await?,
                    lang_code: language_code,
                })
                .await?;
            let commands: Vec<Value> = commands
                .into_iter()
                .map(|tl::enums::BotCommand::Command(command)| {
                    json!({"command": command.command, "description": command.description})
                })
                .collect();
            Ok(Value::from(commands).to_string())
        })
        .await
    }
}
