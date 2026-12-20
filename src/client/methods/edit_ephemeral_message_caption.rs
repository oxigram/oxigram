use super::*;

#[pymethods]
impl PyClient {
    /// Edit the caption of the ephemeral message `ephemeral_message_id`
    /// that `receiver_user_id` received in `chat_id`; `invert_media` shows
    /// it above the media. Returns `True`.
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id, caption, entities: "list[dict[str, Any]] | None" = None, invert_media = false, reply_markup: "dict[str, Any] | None" = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_ephemeral_message_caption(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
        caption: String,
        entities: Option<Arg<Vec<Entity>>>,
        invert_media: bool,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<bool> {
        let edit = EphemeralEdit {
            text: Some(caption),
            entities: tl_entities(entities)?,
            reply_markup: tl_reply_markup(reply_markup)?,
            invert_media,
            ..EphemeralEdit::default()
        };
        self.run(move |ctx| async move {
            edit_ephemeral(&ctx, chat_id, receiver_user_id, ephemeral_message_id, edit).await
        })
        .await
    }
}
