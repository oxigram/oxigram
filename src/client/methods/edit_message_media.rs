use super::*;

#[pymethods]
impl PyClient {
    /// Replace a message's media (Pyrogram's `edit_message_media`); returns
    /// the edited message JSON (schema `message`).
    ///
    /// `media` is a local path, raw bytes, an HTTP(S) URL or a `file_id`,
    /// resolved in Pyrogram's order; `media_json` is the `InputMedia*`
    /// descriptor (kind, dimensions, duration, `has_spoiler`,
    /// performer/title, `file_name`). A `caption` of `None` keeps the
    /// original caption; `""` clears it. Local files and bytes go up
    /// through `messages.uploadMedia` and the edit references the echoed id.
    #[pyo3(signature = (chat_id, message_id, media, media_json, thumb = None, caption = None, entities_json = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_media(
        &self,
        chat_id: i64,
        message_id: i32,
        media: Py<PyAny>,
        media_json: String,
        thumb: Option<Py<PyAny>>,
        caption: Option<String>,
        entities_json: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let meta: Value = serde_json::from_str(&media_json)
            .map_err(|e| config_err(format!("invalid media descriptor: {e}")))?;
        let kind = MediaKind::from_input_media(&meta).ok_or_else(|| {
            let name = meta["kind"].as_str().unwrap_or_default();
            config_err(format!("unknown InputMedia kind {name:?}"))
        })?;
        let fields = MediaFields::from_descriptor(&meta, kind);
        let input = MediaInput::classify(&media, kind.kind_string())?;
        let thumb = MediaInput::classify_opt(thumb, "thumb")?;
        let entities = entities_from_json(entities_json.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();

            let spoiler = fields.spoiler;
            let media = match input {
                MediaInput::Local(payload) => {
                    let upload = uploaded_media(&ctx.client, kind, payload, thumb, fields).await?;
                    reupload_reference(&ctx.client, &peer, upload, spoiler).await?
                }
                MediaInput::Url(url) => external_media(kind, url, spoiler, None),
                // Pyrogram's file-id branches set no spoiler.
                MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
            };

            // `None` keeps the original caption: the wire's way of
            // leaving the message field unset.
            let (message, entities) = match caption {
                Some(caption) => (
                    Some(caption),
                    resolve_mention_entities(&ctx.session, entities).await,
                ),
                None => (None, None),
            };

            let echo_text = message.clone().unwrap_or_default();

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::EditMessage {
                    no_webpage: false,
                    invert_media: false,
                    peer,
                    id: message_id,
                    message,
                    media: Some(media),
                    reply_markup,
                    entities,
                    schedule_date: None,
                    schedule_repeat_period: None,
                    quick_reply_shortcut_id: None,
                    rich_message: None,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            ctx.ingest_updates(&updates).await;

            Ok(edited_message_json(&updates, chat_id, message_id, &echo_text).to_string())
        })
        .await
    }
}
