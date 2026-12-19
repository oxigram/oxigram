use super::*;

#[pymethods]
impl PyClient {
    /// Send media already on Telegram's servers by `file_id`, whatever its
    /// type; thumbnail and chat-photo ids are refused as download-only.
    /// Returns the sent message.
    #[pyo3(signature = (chat_id, file_id, caption = "", entities: "list[dict[str, Any]] | None" = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_cached_media(
        &self,
        chat_id: i64,
        file_id: String,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let caption = caption.to_string();
        let entities = tl_entities(entities)?;
        let decoded = unpack_sendable_file_id(&file_id).map_err(to_py_err)?;
        let media_kind = MediaKind::from_file_type(decoded.file_type)
            .map(MediaKind::kind_string)
            .ok_or_else(|| config_err(format!("Unknown file id: {file_id}")))?;

        let reply_markup = tl_reply_markup(reply_markup)?;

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
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}
