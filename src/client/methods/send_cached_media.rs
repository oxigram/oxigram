//! `PyClient::send_cached_media` — one file per pymethod (see `mod.rs`).

use super::*;

/// The schema media kind a file type re-sends as — the `Message.media`
/// value of whatever the wire echoes for it (the fresh id the `file_id`
/// carries is of this kind).
fn file_type_media_kind(file_type: i32) -> Option<&'static str> {
    Some(match file_type {
        FILE_TYPE_PHOTO => crate::convert::MEDIA_KIND_PHOTO,
        FILE_TYPE_VOICE => crate::convert::MEDIA_KIND_VOICE,
        FILE_TYPE_VIDEO => crate::convert::MEDIA_KIND_VIDEO,
        FILE_TYPE_DOCUMENT => crate::convert::MEDIA_KIND_DOCUMENT,
        FILE_TYPE_STICKER => crate::convert::MEDIA_KIND_STICKER,
        FILE_TYPE_AUDIO => crate::convert::MEDIA_KIND_AUDIO,
        FILE_TYPE_ANIMATION => crate::convert::MEDIA_KIND_ANIMATION,
        FILE_TYPE_VIDEO_NOTE => crate::convert::MEDIA_KIND_VIDEO_NOTE,
        _ => return None,
    })
}

#[pymethods]
impl PyClient {
    /// Send any media stored on Telegram's servers using a `file_id` —
    /// Pyrogram's `send_cached_media` / `get_input_media_from_file_id` with
    /// no expected type: photo-family ids answer an `inputMediaPhoto`,
    /// document-family ids an `inputMediaDocument` (whichever send method
    /// the media belongs to, done for you); thumbnails and chat photos are
    /// refused as download-only. Returns the sent message JSON (schema
    /// `message`), the media included.
    ///
    /// The caption parses like every send's — the entity list the Python
    /// layer's parser produced overrides the parse mode — and the send goes
    /// through the shared media core, so the echo's peer lists are ingested
    /// and the message JSON is built from what the wire echoed.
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
        // The caption's entity list, classified while the GIL is held.
        let entities = entities_from_json(entities_json.as_deref())?;
        // The file id decodes without the network — one of the two re-send
        // families, and the kind the echo will carry.
        let decoded = unpack_sendable_file_id(&file_id).map_err(to_py_err)?;
        let media_kind = file_type_media_kind(decoded.file_type)
            .ok_or_else(|| config_err(format!("Unknown file id: {file_id}")))?;

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let media = if decoded.is_photo {
                    tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                        spoiler: false,
                        live_photo: false,
                        id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                            id: decoded.id,
                            access_hash: decoded.access_hash,
                            file_reference: decoded.file_reference,
                        }),
                        ttl_seconds: None,
                        video: None,
                    })
                } else {
                    tl::enums::InputMedia::Document(tl::types::InputMediaDocument {
                        spoiler: false,
                        id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                            id: decoded.id,
                            access_hash: decoded.access_hash,
                            file_reference: decoded.file_reference,
                        }),
                        video_cover: None,
                        video_timestamp: None,
                        ttl_seconds: None,
                        query: None,
                    })
                };

                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    &caption,
                    entities,
                    SendOptions {
                        silent: disable_notification,
                        schedule_date,
                        noforwards: protect_content,
                    },
                    reply_to_message_id,
                    reply_markup,
                    media_kind,
                )
                .await
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
