use super::*;

#[pymethods]
impl PyClient {
    /// The bot's own name, short description (`about`) and description for
    /// the users of `language_code` (`bots.getBotInfo`), as schema
    /// `{name, about, description}`.
    #[pyo3(signature = (language_code))]
    async fn get_bot_info(&self, language_code: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let tl::enums::bots::BotInfo::Info(info) = ctx
                .invoke(&tl::functions::bots::GetBotInfo {
                    bot: None,
                    lang_code: language_code,
                })
                .await?;
            Ok(Schema(json!({
                "name": info.name,
                "about": info.about,
                "description": info.description,
            })))
        })
        .await
    }
}
