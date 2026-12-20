use super::*;

#[pymethods]
impl PyClient {
    /// Set a channel's emoji status (a custom emoji id, optionally until a
    /// date), or with no emoji clear it (`channels.updateEmojiStatus`).
    #[pyo3(signature = (chat_id, custom_emoji_id = None, until_date = None))]
    async fn set_chat_emoji_status(
        &self,
        chat_id: i64,
        custom_emoji_id: Option<i64>,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let channel = ctx.channel_ref(chat_id).await?;
            let emoji_status = match custom_emoji_id {
                Some(document_id) => tl::enums::EmojiStatus::Status(tl::types::EmojiStatus {
                    document_id,
                    until: until_date,
                }),
                None => tl::enums::EmojiStatus::Empty,
            };
            ctx.invoke_updates(&tl::functions::channels::UpdateEmojiStatus {
                channel: channel.into(),
                emoji_status,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
