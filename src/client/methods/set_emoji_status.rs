use super::*;

#[pymethods]
impl PyClient {
    /// Set the account's emoji status (a custom emoji id, optionally until
    /// a date), or with no emoji clear it.
    #[pyo3(signature = (custom_emoji_id = None, until_date = None))]
    async fn set_emoji_status(
        &self,
        custom_emoji_id: Option<i64>,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let emoji_status = match custom_emoji_id {
                Some(document_id) => tl::enums::EmojiStatus::Status(tl::types::EmojiStatus {
                    document_id,
                    until: until_date,
                }),
                None => tl::enums::EmojiStatus::Empty,
            };
            ctx.invoke(&tl::functions::account::UpdateEmojiStatus { emoji_status })
                .await?;
            Ok(())
        })
        .await
    }
}
