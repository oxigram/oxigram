use super::*;

#[pymethods]
impl PyClient {
    /// Replace the data the bot's own profile widget shows one user
    /// (`bots.editProfileWidgetChatData`).
    #[pyo3(signature = (user_id, chat_data))]
    async fn edit_profile_widget_chat_data(
        &self,
        user_id: i64,
        chat_data: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            ctx.invoke(&tl::functions::bots::EditProfileWidgetChatData {
                user_id: user.into(),
                chat_data,
            })
            .await
        })
        .await
    }
}
