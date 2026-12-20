use super::*;

#[pymethods]
impl PyClient {
    /// Replace the inline keyboard of the ephemeral message
    /// `ephemeral_message_id` that `receiver_user_id` received in `chat_id`;
    /// `None` removes it. Returns `True`.
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id, reply_markup: "dict[str, Any] | None" = None))]
    async fn edit_ephemeral_message_reply_markup(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<bool> {
        // An empty inline keyboard removes the one the message has.
        let reply_markup = tl_reply_markup(reply_markup)?.unwrap_or(
            tl::enums::ReplyMarkup::ReplyInlineMarkup(tl::types::ReplyInlineMarkup {
                rows: Vec::new(),
                force_reply: false,
            }),
        );
        let edit = EphemeralEdit {
            reply_markup: Some(reply_markup),
            ..EphemeralEdit::default()
        };
        self.run(move |ctx| async move {
            edit_ephemeral(&ctx, chat_id, receiver_user_id, ephemeral_message_id, edit).await
        })
        .await
    }
}
