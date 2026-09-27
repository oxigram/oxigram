//! `PyClient::edit_message_media` — one file per pymethod (see `mod.rs`).

use super::*;

/// The `InputMedia*` kind the Python layer named — Pyrogram's five, each
/// with its own upload-attribute set, URL behavior and file-id type (the
/// exact branches of Pyrogram's `edit_message_media`).
#[derive(Clone, Copy)]
enum EditKind {
    Photo,
    Video,
    Audio,
    Animation,
    Document,
}

impl EditKind {
    fn from_name(name: &str) -> Option<Self> {
        match name {
            "photo" => Some(Self::Photo),
            "video" => Some(Self::Video),
            "audio" => Some(Self::Audio),
            "animation" => Some(Self::Animation),
            "document" => Some(Self::Document),
            _ => None,
        }
    }

    /// Pyrogram's mime fallback when the file name carries no hint.
    fn mime_fallback(self) -> &'static str {
        match self {
            Self::Photo => "image/jpeg",
            Self::Video | Self::Animation => "video/mp4",
            Self::Audio => "audio/mpeg",
            Self::Document => "application/zip",
        }
    }

    /// The name raw bytes are uploaded under when the caller gave none.
    fn default_name(self) -> String {
        match self {
            Self::Photo => "photo.jpg".to_string(),
            Self::Video => "video.mp4".to_string(),
            Self::Audio => "audio.mp3".to_string(),
            Self::Animation => "animation.mp4".to_string(),
            Self::Document => "file.bin".to_string(),
        }
    }

    /// The packed file-id type this kind re-sends, checked against exactly
    /// Pyrogram's "Expected X, got Y file id instead" error.
    fn expected_file_type(self) -> i32 {
        match self {
            Self::Photo => FILE_TYPE_PHOTO,
            Self::Video => FILE_TYPE_VIDEO,
            Self::Audio => FILE_TYPE_AUDIO,
            Self::Animation => FILE_TYPE_ANIMATION,
            Self::Document => FILE_TYPE_DOCUMENT,
        }
    }
}

/// Pyrogram's edit-time upload flow: the new file goes up through
/// `messages.uploadMedia` and the fresh id the wire echoes is what
/// `messages.editMessage` then references (photos as `InputPhoto`,
/// everything else as `InputDocument`) — the attributes attached exactly
/// as its edit does, in its order.
#[allow(clippy::too_many_arguments)]
async fn upload_edit_media(
    client: &Client,
    peer: &tl::enums::InputPeer,
    kind: EditKind,
    spoiler: bool,
    name: String,
    data: Vec<u8>,
    width: i32,
    height: i32,
    duration: f64,
    supports_streaming: bool,
    performer: Option<String>,
    title: Option<String>,
    thumb: Option<tl::enums::InputFile>,
) -> Result<tl::enums::InputMedia, Value> {
    let filename = |name: &str| {
        tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
            file_name: name.to_string(),
        })
    };
    // The uploaded input media: a photo for photos, an attributed document
    // for the four document kinds (Pyrogram's edit attaches no
    // `force_file` — the mime type alone keeps the document kind).
    let input = match kind {
        EditKind::Photo => uploaded_photo(client, data, name, spoiler, None).await?,
        EditKind::Video => {
            let attributes = vec![
                tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
                    round_message: false,
                    // `supports_streaming or None`: false leaves the flag unset
                    supports_streaming,
                    nosound: false,
                    duration,
                    w: width,
                    h: height,
                    preload_prefix_size: None,
                    video_start_ts: None,
                    video_codec: None,
                }),
                filename(&name),
            ];
            uploaded_document(
                client,
                data,
                name,
                kind.mime_fallback(),
                false,
                spoiler,
                None,
                thumb,
                attributes,
            )
            .await?
        }
        EditKind::Audio => {
            let attributes = vec![
                tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
                    voice: false,
                    duration: duration as i32,
                    title,
                    performer,
                    waveform: None,
                }),
                filename(&name),
            ];
            uploaded_document(
                client,
                data,
                name,
                kind.mime_fallback(),
                false,
                false,
                None,
                thumb,
                attributes,
            )
            .await?
        }
        EditKind::Animation => {
            let attributes = vec![
                tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
                    round_message: false,
                    // send_animation hardcodes streaming on, and so does
                    // its edit branch
                    supports_streaming: true,
                    nosound: false,
                    duration,
                    w: width,
                    h: height,
                    preload_prefix_size: None,
                    video_start_ts: None,
                    video_codec: None,
                }),
                filename(&name),
                tl::enums::DocumentAttribute::Animated,
            ];
            uploaded_document(
                client,
                data,
                name,
                kind.mime_fallback(),
                false,
                spoiler,
                None,
                thumb,
                attributes,
            )
            .await?
        }
        EditKind::Document => {
            let attributes = vec![filename(&name)];
            uploaded_document(
                client,
                data,
                name,
                kind.mime_fallback(),
                false,
                false,
                None,
                thumb,
                attributes,
            )
            .await?
        }
    };

    let reply = client
        .invoke(&tl::functions::messages::UploadMedia {
            business_connection_id: None,
            peer: peer.clone(),
            media: input,
        })
        .await
        .map_err(|e| invocation_payload(&e))?;

    // The fresh identity the upload echoed, referenced back. The spoiler
    // flag survives the round trip for photo/video/animation — the audio
    // and document branches of Pyrogram's edit never set one.
    let empty = |what: &str| {
        err_payload(
            "media_invalid",
            format!("the uploaded {what} came back empty"),
        )
    };
    match reply {
        tl::enums::MessageMedia::Photo(p) => match p.photo {
            Some(tl::enums::Photo::Photo(photo)) => {
                Ok(tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                    spoiler,
                    live_photo: false,
                    id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                        id: photo.id,
                        access_hash: photo.access_hash,
                        file_reference: photo.file_reference,
                    }),
                    ttl_seconds: None,
                    video: None,
                }))
            }
            _ => Err(empty("photo")),
        },
        tl::enums::MessageMedia::Document(d) => {
            let spoiler = matches!(kind, EditKind::Video | EditKind::Animation) && spoiler;
            match d.document {
                Some(tl::enums::Document::Document(document)) => Ok(
                    tl::enums::InputMedia::Document(tl::types::InputMediaDocument {
                        spoiler,
                        id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                            id: document.id,
                            access_hash: document.access_hash,
                            file_reference: document.file_reference,
                        }),
                        video_cover: None,
                        video_timestamp: None,
                        ttl_seconds: None,
                        query: None,
                    }),
                ),
                _ => Err(empty("document")),
            }
        }
        _ => Err(err_payload(
            "media_invalid",
            "the upload replied with no usable media",
        )),
    }
}

#[pymethods]
impl PyClient {
    /// Replace a message's media (Pyrogram's `edit_message_media`); returns
    /// the edited message JSON (schema `message`), new media included.
    ///
    /// `media` is one of Pyrogram's four input kinds — a local file path,
    /// raw bytes, an HTTP(S) URL (fetched by Telegram) or an existing
    /// `file_id` — resolved in exactly Pyrogram's order (existing file,
    /// then URL, then file_id). `media_json` carries the `InputMedia*`
    /// descriptor: the kind and its per-kind fields (dimensions, duration,
    /// `has_spoiler`, performer/title, the upload `file_name`).
    ///
    /// A `caption` of `None` keeps the original caption — the wire's way
    /// of leaving the message text unset (Pyrogram's own contract: only
    /// an explicit caption is written, `""` included, which clears it).
    /// Local files and bytes follow Pyrogram's edit flow: they upload
    /// through `messages.uploadMedia` and the echoed id is what the raw
    /// `messages.editMessage` references.
    #[pyo3(signature = (chat_id, message_id, media, media_json, thumb = None, caption = None, parse_mode = "markdown", entities_json = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_media(
        &self,
        chat_id: i64,
        message_id: i32,
        media: Py<PyAny>,
        media_json: String,
        thumb: Option<Py<PyAny>>,
        caption: Option<String>,
        parse_mode: &str,
        entities_json: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        // The InputMedia descriptor: the kind plus its per-kind fields.
        let meta: Value = serde_json::from_str(&media_json)
            .map_err(|e| config_err(format!("invalid media descriptor: {e}")))?;
        let kind_name = meta["kind"].as_str().unwrap_or_default().to_string();
        let kind = EditKind::from_name(&kind_name)
            .ok_or_else(|| config_err(format!("unknown InputMedia kind {kind_name:?}")))?;
        let spoiler = meta["has_spoiler"].as_bool().unwrap_or(false);
        let width = meta["width"].as_i64().unwrap_or(0) as i32;
        let height = meta["height"].as_i64().unwrap_or(0) as i32;
        let duration = meta["duration"].as_f64().unwrap_or_default();
        // InputMediaVideo's own default is True, like Pyrogram's.
        let supports_streaming = meta["supports_streaming"].as_bool().unwrap_or(true);
        let performer = meta["performer"].as_str().map(str::to_string);
        let title = meta["title"].as_str().map(str::to_string);
        let file_name = meta["file_name"].as_str().map(str::to_string);

        // Pyrogram's media resolution order, classified while the GIL is
        // held (the coroutine's first poll).
        let input = MediaInput::classify(&media, kind_name.as_str())?;
        let thumb_input = match thumb {
            Some(value) => Some(MediaInput::classify(&value, "thumb")?),
            None => None,
        };

        let entities = entities_from_json(entities_json.as_deref())?;
        let parse_mode = parse_mode.to_string();

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let peer: tl::enums::InputPeer = peer_ref.into();

                let thumb_file = match thumb_input {
                    Some(input) => uploaded_thumb(&client, input).await?,
                    None => None,
                };

                let media = match input {
                    MediaInput::File(path) => {
                        let path = std::path::PathBuf::from(path);
                        let data = std::fs::read(&path).map_err(|e| {
                            err_payload(
                                "io",
                                format!("failed to read media {}: {e}", path.display()),
                            )
                        })?;
                        // Pyrogram's edit uploads under the local file's
                        // name, its `file_name` argument overriding it.
                        let name = file_name.clone().unwrap_or_else(|| {
                            path.file_name()
                                .map(|n| n.to_string_lossy().into_owned())
                                .unwrap_or_default()
                        });
                        upload_edit_media(
                            &client,
                            &peer,
                            kind,
                            spoiler,
                            name,
                            data,
                            width,
                            height,
                            duration,
                            supports_streaming,
                            performer,
                            title,
                            thumb_file,
                        )
                        .await?
                    }
                    MediaInput::Bytes(data) => {
                        let name = file_name.clone().unwrap_or_else(|| kind.default_name());
                        upload_edit_media(
                            &client,
                            &peer,
                            kind,
                            spoiler,
                            name,
                            data,
                            width,
                            height,
                            duration,
                            supports_streaming,
                            performer,
                            title,
                            thumb_file,
                        )
                        .await?
                    }
                    // Telegram fetches the file itself; the echo carries
                    // whatever it produced.
                    MediaInput::Url(url) => match kind {
                        EditKind::Photo => tl::enums::InputMedia::PhotoExternal(
                            tl::types::InputMediaPhotoExternal {
                                spoiler,
                                url,
                                ttl_seconds: None,
                            },
                        ),
                        // The audio and document branches of Pyrogram's
                        // edit pass no spoiler on external URLs.
                        EditKind::Audio | EditKind::Document => {
                            tl::enums::InputMedia::DocumentExternal(
                                tl::types::InputMediaDocumentExternal {
                                    spoiler: false,
                                    url,
                                    ttl_seconds: None,
                                    video_cover: None,
                                    video_timestamp: None,
                                },
                            )
                        }
                        EditKind::Video | EditKind::Animation => {
                            tl::enums::InputMedia::DocumentExternal(
                                tl::types::InputMediaDocumentExternal {
                                    spoiler,
                                    url,
                                    ttl_seconds: None,
                                    video_cover: None,
                                    video_timestamp: None,
                                },
                            )
                        }
                    },
                    // The stateless swap: the packed file_id carries the
                    // document's identity — checked against the type this
                    // kind accepts, exactly Pyrogram's error. Its file-id
                    // branches set no spoiler.
                    MediaInput::FileId(file_id) => match kind {
                        EditKind::Photo => {
                            let (id, access_hash, file_reference) = unpack_photo_file_id(&file_id)?;
                            tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                                spoiler: false,
                                live_photo: false,
                                id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                                    id,
                                    access_hash,
                                    file_reference,
                                }),
                                ttl_seconds: None,
                                video: None,
                            })
                        }
                        _ => {
                            let (id, access_hash, file_reference) =
                                unpack_document_file_id(&file_id, kind.expected_file_type())?;
                            tl::enums::InputMedia::Document(tl::types::InputMediaDocument {
                                spoiler: false,
                                id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                                    id,
                                    access_hash,
                                    file_reference,
                                }),
                                video_cover: None,
                                video_timestamp: None,
                                ttl_seconds: None,
                                query: None,
                            })
                        }
                    },
                };

                // The new caption, or the parse mode the caller asked for
                // when there is none — `None` keeps the original, the
                // wire's way of leaving the message field unset.
                let (message, entities) = match caption {
                    Some(caption) => match entities {
                        Some(entities) => (
                            Some(caption),
                            resolve_mention_entities(&session, entities).await,
                        ),
                        None => {
                            let (caption, entities) = parse_text(&parse_mode, &caption);
                            (
                                Some(caption),
                                resolve_mention_entities(&session, entities).await,
                            )
                        }
                    },
                    None => (None, None),
                };

                // The echo's fallback text: the new caption, if there is one.
                let echo_text = message.clone().unwrap_or_default();

                let updates = client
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

                // The reply's peer lists ride along with the edited message;
                // ingest them so nothing the wire returned is lost.
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;

                Ok((
                    edited_message_json(&updates, chat_id, message_id, &echo_text),
                    refs,
                ))
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
