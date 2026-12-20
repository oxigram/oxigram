use super::*;

#[pymethods]
impl PyClient {
    /// Send a live photo: the still `photo` with its short `video`, each a
    /// local path, raw bytes or a `file_id` (a photo's, a video's), never a
    /// URL. The video is uploaded first (`messages.uploadMedia`, `progress`
    /// following it) and rides on the photo media (`live_photo`). Returns
    /// the sent message.
    #[pyo3(signature = (chat_id, photo, video, photo_file_name = None, video_file_name = None, caption = "", has_spoiler = false, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_live_photo(
        &self,
        chat_id: i64,
        photo: Py<PyAny>,
        video: Py<PyAny>,
        photo_file_name: Option<String>,
        video_file_name: Option<String>,
        caption: &str,
        has_spoiler: bool,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        entities: Option<Arg<Vec<Entity>>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let (photo, video) = classify_live_photo(&photo, &video)?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let caption = caption.to_string();

        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let fields = MediaFields {
                file_name: video_file_name,
                progress,
                ..MediaFields::default()
            };
            let video = live_photo_video(&ctx, &peer, video, fields, options.business()).await?;
            let mut media = match photo {
                MediaInput::Local(payload) => {
                    let fields = MediaFields {
                        file_name: photo_file_name,
                        spoiler: has_spoiler,
                        ..MediaFields::default()
                    };
                    uploaded_media(&ctx.client, MediaKind::Photo, payload, None, fields).await?
                }
                MediaInput::FileId(file_id) => {
                    file_id_media(&file_id, MediaKind::Photo, has_spoiler, None)?
                }
                MediaInput::Url(_) => {
                    return Err(err_payload("config", "live photos can't be sent by URL"));
                }
            };
            set_live_photo(&mut media, video);
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                MEDIA_KIND_LIVE_PHOTO,
                Caption {
                    text: caption,
                    entities,
                },
                options,
                reply_markup,
            )
            .await
            .map(Schema)
        })
        .await
    }
}
