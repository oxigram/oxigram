use super::*;
use crate::client::media::AlbumItem;
use crate::client::rich_messages::{InputRichMessageArg, RichSend};

#[pymethods]
impl PyClient {
    /// Edit the text of the ephemeral message `ephemeral_message_id` that
    /// `receiver_user_id` received in `chat_id` (`ephemeral.editMessage`),
    /// with the entities the Python layer parsed, or `rich_message` (with
    /// the `media` it names, as in `send_rich_message`) in its place.
    /// Returns `True`.
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id, text, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, rich_message: "dict[str, Any] | None" = None, rich_media = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_ephemeral_message_text(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
        text: String,
        entities: Option<Arg<Vec<Entity>>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        rich_message: Option<Arg<InputRichMessageArg>>,
        rich_media: Option<Vec<AlbumItem>>,
    ) -> PyResult<bool> {
        let rich = rich_message
            .map(|rich_message| RichSend::new(rich_message, rich_media))
            .transpose()?;
        let mut edit = EphemeralEdit {
            // a rich message replaces the text
            text: rich.is_none().then_some(text),
            entities: tl_entities(entities)?,
            reply_markup: tl_reply_markup(reply_markup)?,
            ..EphemeralEdit::default()
        };
        self.run(move |ctx| async move {
            if let Some(rich) = rich {
                edit.rich_message = Some(rich.input(&ctx, Some(chat_id), None).await?);
            }
            edit_ephemeral(&ctx, chat_id, receiver_user_id, ephemeral_message_id, edit).await
        })
        .await
    }
}
