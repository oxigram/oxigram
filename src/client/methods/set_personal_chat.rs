use super::*;

#[pymethods]
impl PyClient {
    /// Show the channel `chat_id` on the account's profile, or with no
    /// `chat_id` stop showing one (`account.updatePersonalChannel`).
    #[pyo3(signature = (chat_id = None))]
    async fn set_personal_chat(&self, chat_id: Option<i64>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let channel = match chat_id {
                Some(chat_id) => ctx.channel_ref(chat_id).await?.into(),
                None => tl::enums::InputChannel::Empty,
            };
            ctx.invoke(&tl::functions::account::UpdatePersonalChannel { channel })
                .await
        })
        .await
    }
}
