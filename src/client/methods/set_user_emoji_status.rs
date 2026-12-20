use super::*;

#[pymethods]
impl PyClient {
    /// Set the emoji status of a user who let the bot manage it
    /// (`bots.updateUserEmojiStatus`): the custom emoji `custom_emoji_id`
    /// until `until` (a Unix time), or none without an emoji.
    #[pyo3(signature = (user_id, custom_emoji_id = None, until = None))]
    async fn set_user_emoji_status(
        &self,
        user_id: i64,
        custom_emoji_id: Option<i64>,
        until: Option<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            let emoji_status = match custom_emoji_id {
                Some(document_id) => tl::enums::EmojiStatus::Status(tl::types::EmojiStatus {
                    document_id,
                    until: until.filter(|&until| until > 0),
                }),
                None => tl::enums::EmojiStatus::Empty,
            };
            ctx.invoke(&tl::functions::bots::UpdateUserEmojiStatus {
                user_id: user.into(),
                emoji_status,
            })
            .await
        })
        .await
    }
}
