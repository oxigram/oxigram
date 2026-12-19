use super::*;

#[pymethods]
impl PyClient {
    /// Set the bot's command list (`[{"command", "description"}]`) for a
    /// scope and language.
    #[pyo3(signature = (commands_json, scope_json, language_code = String::new()))]
    async fn set_bot_commands(
        &self,
        commands_json: String,
        scope_json: String,
        language_code: String,
    ) -> PyResult<bool> {
        let commands: Vec<Value> = serde_json::from_str(&commands_json)
            .map_err(|e| config_err(format!("invalid bot commands: {e}")))?;
        let scope: Value = serde_json::from_str(&scope_json)
            .map_err(|e| config_err(format!("invalid command scope: {e}")))?;
        self.run(move |ctx| async move {
            let commands = commands
                .iter()
                .map(|command| {
                    tl::enums::BotCommand::Command(tl::types::BotCommand {
                        ephemeral: false,
                        command: command["command"].as_str().unwrap_or_default().to_string(),
                        description: command["description"]
                            .as_str()
                            .unwrap_or_default()
                            .to_string(),
                    })
                })
                .collect();
            ctx.invoke(&tl::functions::bots::SetBotCommands {
                scope: command_scope(&ctx, &scope).await?,
                lang_code: language_code,
                commands,
            })
            .await
        })
        .await
    }
}
