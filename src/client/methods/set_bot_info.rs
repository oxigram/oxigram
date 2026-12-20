use super::*;

#[pymethods]
impl PyClient {
    /// Set the bot's own name, short description (`about`) or description
    /// for the users of `language_code` (all users without a dedicated one
    /// when empty), through `bots.setBotInfo`. Only the fields given change;
    /// an empty string removes the dedicated value for the language.
    #[pyo3(signature = (language_code, name = None, about = None, description = None))]
    async fn set_bot_info(
        &self,
        language_code: String,
        name: Option<String>,
        about: Option<String>,
        description: Option<String>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::bots::SetBotInfo {
                bot: None,
                lang_code: language_code,
                name,
                about,
                description,
            })
            .await
        })
        .await
    }
}
