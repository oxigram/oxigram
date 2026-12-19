use super::*;

#[pymethods]
impl PyClient {
    /// The bot's menu button in one private chat, or (no `chat_id`) the
    /// default, as `{"type", "text"?, "url"?}` JSON.
    #[pyo3(signature = (chat_id = None))]
    async fn get_chat_menu_button(&self, chat_id: Option<i64>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let button = match chat_id {
                Some(chat_id) => {
                    ctx.invoke(&tl::functions::bots::GetBotMenuButton {
                        user_id: ctx.peer_ref(chat_id).await?.into(),
                    })
                    .await?
                }
                None => {
                    let tl::enums::users::UserFull::Full(full) = ctx
                        .invoke(&tl::functions::users::GetFullUser {
                            id: tl::enums::InputUser::UserSelf,
                        })
                        .await?;
                    let tl::enums::UserFull::Full(user) = full.full_user;
                    user.bot_info
                        .and_then(|tl::enums::BotInfo::Info(info)| info.menu_button)
                        .unwrap_or(tl::enums::BotMenuButton::Default)
                }
            };
            Ok(menu_button_json(&button).to_string())
        })
        .await
    }
}
