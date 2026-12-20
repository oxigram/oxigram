use super::*;

#[pymethods]
impl PyClient {
    /// Show (`active`) or hide one of the usernames of the account, or of
    /// the channel or supergroup `chat_id` (`account.toggleUsername`,
    /// `channels.toggleUsername`).
    #[pyo3(signature = (username, active, chat_id = None))]
    async fn toggle_username(
        &self,
        username: String,
        active: bool,
        chat_id: Option<i64>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            match chat_id {
                Some(chat_id) => {
                    let channel = ctx.channel_ref(chat_id).await?;
                    ctx.invoke(&tl::functions::channels::ToggleUsername {
                        channel: channel.into(),
                        username,
                        active,
                    })
                    .await
                }
                None => {
                    ctx.invoke(&tl::functions::account::ToggleUsername { username, active })
                        .await
                }
            }
        })
        .await
    }
}
