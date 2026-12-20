use super::*;

#[pymethods]
impl PyClient {
    /// Replace a message's media; returns the edited message.
    ///
    /// `media` is a local path, raw bytes, an HTTP(S) URL or a `file_id`;
    /// `media_meta` is the `InputMedia*` descriptor (kind, dimensions,
    /// duration, `has_spoiler`, `show_caption_above_media`, performer/title,
    /// `file_name`). A `caption`
    /// of `None` keeps the original caption; `""` clears it.
    /// `business_connection_id` edits a business account's message. A
    /// video's `cover` (a photo, in any of the media input forms) and its
    /// `start_timestamp` (in `media_meta`) go on the new video, and a live
    /// photo's video (`live_video`, `kind` `live_photo`) on the new photo.
    #[pyo3(signature = (chat_id, message_id, media, media_meta: "dict[str, Any]", thumb = None, caption = None, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, business_connection_id = None, cover = None, live_video = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_media(
        &self,
        chat_id: i64,
        message_id: i32,
        media: Py<PyAny>,
        media_meta: Arg<InputMediaArg>,
        thumb: Option<Py<PyAny>>,
        caption: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        business_connection_id: Option<String>,
        cover: Option<Py<PyAny>>,
        live_video: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let Arg(meta) = media_meta;
        let kind = MediaKind::from_input_media(&meta)
            .ok_or_else(|| config_err(format!("unknown InputMedia kind {:?}", meta.kind)))?;
        let fields = MediaFields::from_descriptor(&meta, kind);
        let invert_media = meta.show_caption_above_media;
        let video_start = VideoStart {
            cover: MediaInput::classify_opt(cover, "cover")?,
            timestamp: meta.start_timestamp,
        };
        let (input, live_video) = if meta.kind == "live_photo" {
            let video = live_video.ok_or_else(|| config_err("a live photo needs its video"))?;
            let (photo, video) = classify_live_photo(&media, &video)?;
            (photo, Some(video))
        } else {
            (MediaInput::classify(&media, kind.kind_string())?, None)
        };
        let thumb = MediaInput::classify_opt(thumb, "thumb")?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();

            let spoiler = fields.spoiler;
            let mut media = match input {
                MediaInput::Local(payload) => {
                    let upload = uploaded_media(&ctx.client, kind, payload, thumb, fields).await?;
                    reupload_reference(&ctx.client, &peer, upload, spoiler, business).await?
                }
                MediaInput::Url(url) => external_media(kind, url, spoiler, None),
                // Pyrogram's file-id branches set no spoiler.
                MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
            };
            video_start
                .apply(&ctx, chat_id, &mut media, business)
                .await?;
            if let Some(video) = live_video {
                let video =
                    live_photo_video(&ctx, &peer, video, MediaFields::default(), business).await?;
                set_live_photo(&mut media, video);
            }

            let (message, entities) = match caption {
                Some(caption) => (
                    Some(caption),
                    resolve_mention_entities(&ctx.session, entities).await,
                ),
                None => (None, None),
            };

            let echo_text = message.clone().unwrap_or_default();

            let request = tl::functions::messages::EditMessage {
                no_webpage: false,
                invert_media,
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
            };
            let updates = ctx.invoke_as(business, request).await?;

            ctx.ingest_updates(&updates).await;

            let mut edited = edited_message_json(&updates, chat_id, message_id, &echo_text);
            tag_business(&mut edited, business);
            Ok(edited.into())
        })
        .await
    }
}
