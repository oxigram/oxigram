use super::*;

#[pymethods]
impl PyClient {
    /// Send any media stored on Telegram's servers by `file_id`, whatever
    /// its type (Pyrogram's `send_cached_media`): photo ids re-send as
    /// `inputMediaPhoto`, document ids as `inputMediaDocument`; thumbnail
    /// and chat-photo ids are refused as download-only. Returns the sent
    /// message JSON (schema `message`).
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, file_id, caption = "", entities_json = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    async fn send_cached_media(
        &self,
        chat_id: i64,
        file_id: String,
        caption: &str,
        entities_json: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let caption = caption.to_string();
        let entities = entities_from_json(entities_json.as_deref())?;
        let decoded = unpack_sendable_file_id(&file_id).map_err(to_py_err)?;
        let media_kind = MediaKind::from_file_type(decoded.file_type)
            .map(MediaKind::kind_string)
            .ok_or_else(|| config_err(format!("Unknown file id: {file_id}")))?;

        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = if decoded.is_photo {
                input_photo_media(
                    decoded.id,
                    decoded.access_hash,
                    decoded.file_reference,
                    false,
                    None,
                )
            } else {
                input_document_media(
                    decoded.id,
                    decoded.access_hash,
                    decoded.file_reference,
                    false,
                    None,
                )
            };

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                media_kind,
                Caption {
                    text: caption,
                    entities,
                },
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to_message_id,
                },
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
