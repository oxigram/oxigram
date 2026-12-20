use super::*;

#[pymethods]
impl PyClient {
    /// Replace the media of the ephemeral message `ephemeral_message_id`
    /// that `receiver_user_id` received in `chat_id`, with the media and
    /// descriptor `edit_message_media` takes; a `caption` of `None` keeps
    /// the message's caption. Returns `True`.
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id, media, media_meta: "dict[str, Any]", thumb = None, caption = None, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, cover = None, live_video = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_ephemeral_message_media(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
        media: Py<PyAny>,
        media_meta: Arg<InputMediaArg>,
        thumb: Option<Py<PyAny>>,
        caption: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        cover: Option<Py<PyAny>>,
        live_video: Option<Py<PyAny>>,
    ) -> PyResult<bool> {
        let Arg(meta) = media_meta;
        let new_media = EditMedia::parse(&media, meta, thumb, cover, live_video)?;
        let mut edit = EphemeralEdit {
            text: caption,
            entities: tl_entities(entities)?,
            reply_markup: tl_reply_markup(reply_markup)?,
            invert_media: new_media.invert_media,
            ..EphemeralEdit::default()
        };
        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            edit.media = Some(new_media.resolve(&ctx, chat_id, &peer, None).await?);
            edit_ephemeral(&ctx, chat_id, receiver_user_id, ephemeral_message_id, edit).await
        })
        .await
    }
}
