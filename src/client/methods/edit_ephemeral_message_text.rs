use super::*;

#[pymethods]
impl PyClient {
    /// Edit the text of the ephemeral message `ephemeral_message_id` that
    /// `receiver_user_id` received in `chat_id` (`ephemeral.editMessage`),
    /// with the entities the Python layer parsed. Returns `True`.
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id, text, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn edit_ephemeral_message_text(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
        text: String,
        entities: Option<Arg<Vec<Entity>>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<bool> {
        let edit = EphemeralEdit {
            text: Some(text),
            entities: tl_entities(entities)?,
            reply_markup: tl_reply_markup(reply_markup)?,
            ..EphemeralEdit::default()
        };
        self.run(move |ctx| async move {
            edit_ephemeral(&ctx, chat_id, receiver_user_id, ephemeral_message_id, edit).await
        })
        .await
    }
}
