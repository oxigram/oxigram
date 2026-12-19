use super::*;

#[pymethods]
impl PyClient {
    /// Set the bot's menu button in one private chat, or (no `chat_id`) the
    /// default for every chat.
    #[pyo3(signature = (chat_id, button: "dict[str, Any]"))]
    async fn set_chat_menu_button(
        &self,
        chat_id: Option<i64>,
        button: Arg<MenuButtonArg>,
    ) -> PyResult<()> {
        let button = menu_button(button.0);
        self.run(move |ctx| async move {
            let user_id = match chat_id {
                Some(chat_id) => ctx.peer_ref(chat_id).await?.into(),
                None => tl::enums::InputUser::UserSelf,
            };
            ctx.invoke(&tl::functions::bots::SetBotMenuButton { user_id, button })
                .await?;
            Ok(())
        })
        .await
    }
}
