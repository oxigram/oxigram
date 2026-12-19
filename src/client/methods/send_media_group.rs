//! `PyClient::send_media_group` — one file per pymethod (see `mod.rs`).

use super::*;

/// The `InputMedia*` kinds a media group accepts — Pyrogram's four (an
/// animation is not a valid member there, and its sender says so).
#[derive(Clone, Copy)]
enum GroupKind {
    Photo,
    Video,
    Audio,
    Document,
}

impl GroupKind {
    fn from_name(name: &str) -> Option<Self> {
        match name {
            "photo" => Some(Self::Photo),
            "video" => Some(Self::Video),
            "audio" => Some(Self::Audio),
            "document" => Some(Self::Document),
            _ => None,
        }
    }

    /// The packed file-id type this kind re-sends.
    fn file_type(self) -> i32 {
        match self {
            Self::Photo => FILE_TYPE_PHOTO,
            Self::Video => FILE_TYPE_VIDEO,
            Self::Audio => FILE_TYPE_AUDIO,
            Self::Document => FILE_TYPE_DOCUMENT,
        }
    }

    /// Pyrogram's mime fallback when the file name carries no hint.
    fn mime_fallback(self) -> &'static str {
        match self {
            Self::Photo => "image/jpeg",
            Self::Video => "video/mp4",
            Self::Audio => "audio/mpeg",
            Self::Document => "application/zip",
        }
    }

    /// The name raw bytes are uploaded under when the caller gave none —
    /// Pyrogram's per-kind `getattr(i.media, "name", …)` defaults.
    fn default_name(self) -> &'static str {
        match self {
            Self::Photo => "photo.jpg",
            Self::Video => "video.mp4",
            Self::Audio => "audio.mp3",
            Self::Document => "file.zip",
        }
    }
}

/// One album member: the classified media input, its thumb, and the
/// descriptor fields the Python layer parsed out of the `InputMedia*`
/// wrapper (kind, dimensions, spoiler, caption with its entity list).
struct GroupItem {
    input: MediaInput,
    thumb_input: Option<MediaInput>,
    kind: GroupKind,
    spoiler: bool,
    width: i32,
    height: i32,
    duration: f64,
    supports_streaming: bool,
    performer: Option<String>,
    title: Option<String>,
    file_name: Option<String>,
    caption: String,
    entities: Vec<tl::enums::MessageEntity>,
}

/// The wire attributes Pyrogram's media-group senders attach, in its order.
fn group_attributes(item: &GroupItem, name: &str) -> Vec<tl::enums::DocumentAttribute> {
    let mut attributes = Vec::new();
    match item.kind {
        GroupKind::Video => {
            attributes.push(tl::enums::DocumentAttribute::Video(
                tl::types::DocumentAttributeVideo {
                    round_message: false,
                    // `supports_streaming or None`: false leaves the flag unset.
                    supports_streaming: item.supports_streaming,
                    nosound: false,
                    duration: item.duration,
                    w: item.width,
                    h: item.height,
                    preload_prefix_size: None,
                    video_start_ts: None,
                    video_codec: None,
                },
            ));
        }
        GroupKind::Audio => {
            attributes.push(tl::enums::DocumentAttribute::Audio(
                tl::types::DocumentAttributeAudio {
                    voice: false,
                    duration: item.duration as i32,
                    title: item.title.clone(),
                    performer: item.performer.clone(),
                    waveform: None,
                },
            ));
        }
        GroupKind::Photo | GroupKind::Document => {}
    }
    attributes.push(tl::enums::DocumentAttribute::Filename(
        tl::types::DocumentAttributeFilename {
            file_name: name.to_string(),
        },
    ));
    attributes
}

/// Resolve one album member to the `InputMedia` the group send references:
/// a fresh upload id for files, bytes and URLs (Pyrogram round-trips them
/// through `messages.uploadMedia` and references the echo — the flow that
/// makes albums), or the packed file_id's identity re-sent statelessly.
async fn group_item_media(
    client: &Client,
    peer: &tl::enums::InputPeer,
    item: &GroupItem,
) -> Result<tl::enums::InputMedia, Value> {
    // The stateless re-send, checked against the type this kind accepts —
    // no spoiler on any file-id branch, like Pyrogram's.
    if let MediaInput::FileId(file_id) = &item.input {
        return match item.kind {
            GroupKind::Photo => {
                let (id, access_hash, file_reference) =
                    unpack_file_id_of_type(file_id, FILE_TYPE_PHOTO)?;
                Ok(tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                    spoiler: false,
                    live_photo: false,
                    id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                        id,
                        access_hash,
                        file_reference,
                    }),
                    ttl_seconds: None,
                    video: None,
                }))
            }
            _ => {
                let (id, access_hash, file_reference) =
                    unpack_file_id_of_type(file_id, item.kind.file_type())?;
                Ok(tl::enums::InputMedia::Document(
                    tl::types::InputMediaDocument {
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
                    },
                ))
            }
        };
    }

    let input = match &item.input {
        // A local file: read it, upload under its name — the attributes each
        // kind's branch attaches, the thumb alongside them.
        MediaInput::File(path) => {
            let path = std::path::PathBuf::from(path);
            let data = std::fs::read(&path).map_err(|e| {
                err_payload(
                    "io",
                    format!("failed to read media {}: {e}", path.display()),
                )
            })?;
            // Pyrogram's group senders upload under the local file's name.
            let name = path
                .file_name()
                .map(|n| n.to_string_lossy().into_owned())
                .unwrap_or_default();
            group_upload_input(client, item, data, name).await?
        }
        // Raw bytes: the binary object's name (the Python layer lifted it
        // into the descriptor) or the kind's default.
        MediaInput::Bytes(data) => {
            let name = item
                .file_name
                .clone()
                .unwrap_or_else(|| item.kind.default_name().to_string());
            group_upload_input(client, item, data.clone(), name).await?
        }
        // Telegram fetches the file itself; the upload echoes the real id
        // the group then references.
        MediaInput::Url(url) => match item.kind {
            GroupKind::Photo => {
                tl::enums::InputMedia::PhotoExternal(tl::types::InputMediaPhotoExternal {
                    spoiler: item.spoiler,
                    url: url.clone(),
                    ttl_seconds: None,
                })
            }
            // The audio/document branches of Pyrogram's group sender pass
            // no spoiler on external URLs.
            GroupKind::Audio | GroupKind::Document => {
                tl::enums::InputMedia::DocumentExternal(tl::types::InputMediaDocumentExternal {
                    spoiler: false,
                    url: url.clone(),
                    ttl_seconds: None,
                    video_cover: None,
                    video_timestamp: None,
                })
            }
            GroupKind::Video => {
                tl::enums::InputMedia::DocumentExternal(tl::types::InputMediaDocumentExternal {
                    spoiler: item.spoiler,
                    url: url.clone(),
                    ttl_seconds: None,
                    video_cover: None,
                    video_timestamp: None,
                })
            }
        },
        MediaInput::FileId(_) => unreachable!("handled above"),
    };

    upload_group_media(client, peer, item, input).await
}

/// The `inputMediaUploadedPhoto` / `inputMediaUploadedDocument` for a file
/// or bytes member: a photo for photos, an attributed document for the
/// three document kinds (Pyrogram's exact per-kind attribute sets), the
/// thumb uploaded alongside.
async fn group_upload_input(
    client: &Client,
    item: &GroupItem,
    data: Vec<u8>,
    name: String,
) -> Result<tl::enums::InputMedia, Value> {
    match item.kind {
        GroupKind::Photo => uploaded_photo(client, data, name, item.spoiler, None).await,
        _ => {
            let thumb = match &item.thumb_input {
                Some(input) => uploaded_thumb(client, input.clone()).await?,
                None => None,
            };
            let attributes = group_attributes(item, &name);
            uploaded_document(
                client,
                data,
                name,
                item.kind.mime_fallback(),
                false,
                false,
                None,
                thumb,
                attributes,
            )
            .await
        }
    }
}

/// Pyrogram's edit-time upload flow, group edition: hand the upload input
/// to `messages.uploadMedia` and reference the fresh id the wire echoes
/// (photos as `InputPhoto`, everything else as `InputDocument`) — the
/// spoiler preserved for the photo/video kinds, the way their branches set
/// it on the referencing media.
async fn upload_group_media(
    client: &Client,
    peer: &tl::enums::InputPeer,
    item: &GroupItem,
    input: tl::enums::InputMedia,
) -> Result<tl::enums::InputMedia, Value> {
    let reply = client
        .invoke(&tl::functions::messages::UploadMedia {
            business_connection_id: None,
            peer: peer.clone(),
            media: input,
        })
        .await
        .map_err(|e| invocation_payload(&e))?;

    let empty = || err_payload("media_invalid", "the uploaded media came back empty");
    match reply {
        tl::enums::MessageMedia::Photo(p) => match p.photo {
            Some(tl::enums::Photo::Photo(photo)) => {
                Ok(tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                    spoiler: item.spoiler,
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
            _ => Err(empty()),
        },
        tl::enums::MessageMedia::Document(d) => {
            let spoiler = matches!(item.kind, GroupKind::Video) && item.spoiler;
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
                _ => Err(empty()),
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
    /// Send a group of photos or videos as an album — Pyrogram's
    /// `send_media_group` over the raw `messages.sendMultiMedia`: each
    /// `InputMedia*` member is resolved like Pyrogram does (local files,
    /// bytes and URLs round-trip through `messages.uploadMedia` and the
    /// fresh id is what the album references; `file_id`s re-send
    /// statelessly), and every member's caption rides its own
    /// `inputSingleMedia` with the entity list the Python layer's parser
    /// produced.
    ///
    /// `items` carries one `(media, thumb, meta_json)` tuple per member —
    /// `meta_json` is the descriptor: `kind` (photo/video/audio/document),
    /// `has_spoiler`, dimensions/duration, `supports_streaming`,
    /// performer/title, the upload `file_name`, and the parsed caption
    /// (`caption` + `entities_json`).
    ///
    /// Returns the sent messages as a JSON list (schema `message`, in
    /// send order), the echo's peer lists ingested. Telegram judges the
    /// member count (2–10) and lengths — invalid groups come back as the
    /// mapped RPC errors.
    #[pyo3(signature = (chat_id, items, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None))]
    async fn send_media_group(
        &self,
        chat_id: i64,
        items: Vec<(Py<PyAny>, Option<Py<PyAny>>, String)>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
    ) -> PyResult<String> {
        // Everything Python-typed is classified while the GIL is held (the
        // coroutine's first poll).
        let mut group_items = Vec::with_capacity(items.len());
        for (media, thumb, meta_json) in items {
            let meta: Value = serde_json::from_str(&meta_json)
                .map_err(|e| config_err(format!("invalid media descriptor: {e}")))?;
            let kind_name = meta["kind"].as_str().unwrap_or_default().to_string();
            let kind = GroupKind::from_name(&kind_name).ok_or_else(|| {
                config_err(format!(
                    "{kind_name:?} is not a supported type for send_media_group"
                ))
            })?;
            let input = MediaInput::classify(&media, kind_name.as_str())?;
            let thumb_input = match thumb {
                Some(value) => Some(MediaInput::classify(&value, "thumb")?),
                None => None,
            };
            let entities = entities_from_json(meta["entities_json"].as_str())?;
            group_items.push(GroupItem {
                input,
                thumb_input,
                kind,
                spoiler: meta["has_spoiler"].as_bool().unwrap_or(false),
                width: meta["width"].as_i64().unwrap_or(0) as i32,
                height: meta["height"].as_i64().unwrap_or(0) as i32,
                duration: meta["duration"].as_f64().unwrap_or_default(),
                supports_streaming: meta["supports_streaming"].as_bool().unwrap_or(true),
                performer: meta["performer"].as_str().map(str::to_string),
                title: meta["title"].as_str().map(str::to_string),
                file_name: meta["file_name"].as_str().map(str::to_string),
                caption: meta["caption"].as_str().unwrap_or_default().to_string(),
                entities,
            });
        }

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };
                let peer: tl::enums::InputPeer = peer_ref.into();

                // One single-media per member, its own random id, its own
                // caption and entities (mention entities bound to the
                // session's access hashes like every send).
                let mut multi_media = Vec::with_capacity(group_items.len());
                for item in &group_items {
                    let media = group_item_media(&client, &peer, item).await?;
                    let entities = resolve_mention_entities(&session, item.entities.clone()).await;
                    multi_media.push(tl::enums::InputSingleMedia::Media(
                        tl::types::InputSingleMedia {
                            media,
                            random_id: generate_random_id(),
                            message: item.caption.clone(),
                            entities,
                        },
                    ));
                }

                let updates = client
                    .invoke(&tl::functions::messages::SendMultiMedia {
                        silent: disable_notification,
                        background: false,
                        clear_draft: false,
                        noforwards: protect_content,
                        update_stickersets_order: false,
                        invert_media: false,
                        allow_paid_floodskip: false,
                        peer,
                        reply_to: reply_to_message_id.map(input_reply_to),
                        multi_media,
                        schedule_date,
                        send_as: None,
                        quick_reply_shortcut: None,
                        effect: None,
                        allow_paid_stars: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // Everything the reply carried: peers ingested, every
                // echoed message built from it — the group, in send order.
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;
                let (messages, users, chats): (
                    Vec<tl::enums::Message>,
                    Vec<tl::enums::User>,
                    Vec<tl::enums::Chat>,
                ) = match &updates {
                    tl::enums::Updates::Updates(u) => (
                        sent_group_messages(&u.updates),
                        u.users.clone(),
                        u.chats.clone(),
                    ),
                    tl::enums::Updates::Combined(u) => (
                        sent_group_messages(&u.updates),
                        u.users.clone(),
                        u.chats.clone(),
                    ),
                    _ => (Vec::new(), Vec::new(), Vec::new()),
                };
                let list: Vec<Value> = messages
                    .iter()
                    .map(|message| raw_message_json(message, &users, &chats))
                    .collect();
                Ok((Value::Array(list), refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (messages, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(messages.to_string())
    }
}

/// The new messages of a send echo, in the order the wire lists them — the
/// other updates riding along are not album members.
fn sent_group_messages(updates: &[tl::enums::Update]) -> Vec<tl::enums::Message> {
    updates
        .iter()
        .filter_map(|update| match update {
            tl::enums::Update::NewMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewChannelMessage(u) => Some(u.message.clone()),
            tl::enums::Update::NewScheduledMessage(u) => Some(u.message.clone()),
            _ => None,
        })
        .collect()
}
