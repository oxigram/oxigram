//! The media tiers: upload machinery (grammers'
//! `upload_stream`), Pyrogram's four input kinds, the document-family
//! attribute sets, and the shared `messages.sendMedia` core every media
//! sender funnels through.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use grammers_client::client::Client;
use grammers_client::peer::Peer;
use grammers_client::InvocationError;
use grammers_session::storages::SqliteSession;
use grammers_session::types::PeerRef;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use pyo3::types::PyAny;
use serde_json::Value;

use crate::client::bridge::{
    config_err, err_payload, invocation_payload, native_task_panic, to_py_err, CoreResult, PeerRefs,
};
use crate::client::messaging::{
    entities_from_json, generate_random_id, input_reply_to, parse_text, patch_short_sent_chat,
    raw_reply_markup_from_json, resolve_mention_entities,
};
use crate::client::peers::{ingest_updates, peer_to_ref, resolve_peer_obj};
use crate::client::PyClient;
use crate::convert::sent_message_json;
use crate::file_id::unpack_document_file_id;
use crate::runtime::runtime;

/// The `inputMediaUploadedPhoto` for a to-be-uploaded photo — grammers'
/// `upload_stream` does the multipart mechanics (chunking, md5, parallel
/// parts for big files), and its `bool` replies carry nothing schema-visible.
/// RPC faults surface wrapped in `io::Error`s; the original error keeps its
/// classification when it survives inside.
pub(crate) async fn uploaded_photo(
    client: &Client,
    data: Vec<u8>,
    name: String,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> Result<tl::enums::InputMedia, Value> {
    let size = data.len();
    let mut stream = data.as_slice();
    let uploaded = client
        .upload_stream(&mut stream, size, name)
        .await
        .map_err(|e| {
            e.get_ref()
                .and_then(|inner| inner.downcast_ref::<InvocationError>())
                .map(invocation_payload)
                .unwrap_or_else(|| err_payload("io", e.to_string()))
        })?;
    Ok(tl::enums::InputMedia::UploadedPhoto(
        tl::types::InputMediaUploadedPhoto {
            spoiler,
            live_photo: false,
            file: uploaded.raw,
            stickers: None,
            ttl_seconds,
            video: None,
        },
    ))
}

/// The `inputMediaUploadedDocument` for a to-be-uploaded document — the same
/// upload mechanics as photos (a video, audio file, voice note, animation or
/// plain document are all documents on the wire; only the attributes
/// differ). `mime_type` is guessed the way Pyrogram's senders do (from the
/// file name, with the method's own default as the fallback).
#[allow(clippy::too_many_arguments)]
pub(crate) async fn uploaded_document(
    client: &Client,
    data: Vec<u8>,
    name: String,
    mime_fallback: &str,
    force_file: bool,
    spoiler: bool,
    ttl_seconds: Option<i32>,
    thumb: Option<tl::enums::InputFile>,
    attributes: Vec<tl::enums::DocumentAttribute>,
) -> Result<tl::enums::InputMedia, Value> {
    let mime_type = mime_guess::from_path(&name)
        .first()
        .map(|mime| mime.essence_str().to_string())
        .unwrap_or_else(|| mime_fallback.to_string());

    let size = data.len();
    let mut stream = data.as_slice();
    let uploaded = client
        .upload_stream(&mut stream, size, name)
        .await
        .map_err(|e| {
            e.get_ref()
                .and_then(|inner| inner.downcast_ref::<InvocationError>())
                .map(invocation_payload)
                .unwrap_or_else(|| err_payload("io", e.to_string()))
        })?;

    Ok(tl::enums::InputMedia::UploadedDocument(
        tl::types::InputMediaUploadedDocument {
            nosound_video: false,
            force_file,
            spoiler,
            file: uploaded.raw,
            thumb,
            mime_type,
            attributes,
            stickers: None,
            video_cover: None,
            video_timestamp: None,
            ttl_seconds,
        },
    ))
}

/// Upload a thumbnail (path or bytes — Pyrogram accepts the same file kinds
/// for thumbs as for the media itself).
pub(crate) async fn uploaded_thumb(
    client: &Client,
    input: MediaInput,
) -> Result<Option<tl::enums::InputFile>, Value> {
    let (data, name) = match input {
        MediaInput::File(path) => {
            let path = std::path::PathBuf::from(path);
            let data = std::fs::read(&path).map_err(|e| {
                err_payload(
                    "io",
                    format!("failed to read thumb {}: {e}", path.display()),
                )
            })?;
            let name = path
                .file_name()
                .map(|n| n.to_string_lossy().into_owned())
                .unwrap_or_else(|| "thumb.jpg".to_string());
            (data, name)
        }
        MediaInput::Bytes(data) => (data, "thumb.jpg".to_string()),
        // Telegram fetches URL/file-id thumbs itself — not an upload path.
        _ => return Ok(None),
    };
    let size = data.len();
    let mut stream = data.as_slice();
    let uploaded = client
        .upload_stream(&mut stream, size, name)
        .await
        .map_err(|e| {
            e.get_ref()
                .and_then(|inner| inner.downcast_ref::<InvocationError>())
                .map(invocation_payload)
                .unwrap_or_else(|| err_payload("io", e.to_string()))
        })?;
    Ok(Some(uploaded.raw))
}

/// One of Pyrogram's four media input kinds, in its resolution order: a
/// path that exists on disk is uploaded, an HTTP(S) URL is fetched by
/// Telegram, any other string is a file_id, and bytes are uploaded as-is.
#[derive(Clone)]
pub(crate) enum MediaInput {
    File(String),
    Url(String),
    FileId(String),
    Bytes(Vec<u8>),
}

impl MediaInput {
    /// Classify a Python value (`str` / `bytes`) into the four kinds.
    pub(crate) fn classify(value: &Py<PyAny>, what: &str) -> PyResult<Self> {
        Python::attach(|py| {
            let bound = value.bind(py);
            if let Ok(text) = bound.extract::<String>() {
                if std::path::Path::new(&text).is_file() {
                    Ok(Self::File(text))
                } else if text.starts_with("http://") || text.starts_with("https://") {
                    Ok(Self::Url(text))
                } else {
                    Ok(Self::FileId(text))
                }
            } else if let Ok(data) = bound.extract::<Vec<u8>>() {
                Ok(Self::Bytes(data))
            } else {
                Err(config_err(format!(
                    "{what} must be a local path, raw bytes, an HTTP(S) URL or a file_id"
                )))
            }
        })
    }
}

/// Send a media through the raw `messages.sendMedia` and build the echo —
/// the shared core of every media send (`send_photo` and the document
/// family alike): peers ingested, message built from the echo, the
/// private-send short echo patched with the cached chat.
#[allow(clippy::too_many_arguments)]
pub(crate) async fn send_media_and_echo(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    cached: Option<PeerRef>,
    chat_id: i64,
    media: tl::enums::InputMedia,
    caption: &str,
    parse_mode: &str,
    entities: Option<Vec<tl::enums::MessageEntity>>,
    disable_notification: bool,
    reply_to_message_id: Option<i32>,
    reply_markup: Option<tl::enums::ReplyMarkup>,
    media_kind: &'static str,
) -> Result<(Value, PeerRefs), Value> {
    let peer_ref = match cached {
        Some(peer_ref) => peer_ref,
        None => {
            // Never-seen peer: resolving the full object once yields the ref
            // to send with *and* caches the chat metadata the short-sent
            // patch below may need (the ingest inside the resolve did it) —
            // no second fetch.
            let peer = resolve_peer_obj(client, session, peers_full, chat_id).await?;
            peer_to_ref(&peer, chat_id).await?
        }
    };

    // Same caption parsing as `send_message` runs on its text, unless the
    // caller already parsed the caption (the Python layer's Pyrogram-dialect
    // parser) and sent the entity list.
    let (caption, entities) = match entities {
        Some(entities) => (caption.to_string(), entities),
        None => parse_text(parse_mode, caption),
    };
    let entities = resolve_mention_entities(session, entities).await;

    let random_id = generate_random_id();
    let updates = client
        .invoke(&tl::functions::messages::SendMedia {
            silent: disable_notification,
            background: false,
            clear_draft: false,
            noforwards: false,
            update_stickersets_order: false,
            invert_media: false,
            allow_paid_floodskip: false,
            peer: peer_ref.into(),
            reply_to: reply_to_message_id.map(input_reply_to),
            media,
            message: caption.clone(),
            random_id,
            reply_markup,
            entities,
            schedule_date: None,
            schedule_repeat_period: None,
            send_as: None,
            quick_reply_shortcut: None,
            effect: None,
            allow_paid_stars: None,
            suggested_post: None,
        })
        .await
        .map_err(|e| invocation_payload(&e))?;

    // Everything the reply carried: peers ingested, message built from the
    // echo (short-sent private sends carry no peer list — the patch fills
    // the chat).
    let refs = ingest_updates(client, session, peers_full, &updates).await;
    let mut message_value = sent_message_json(
        &updates,
        chat_id,
        &caption,
        reply_to_message_id,
        random_id,
        Some(media_kind),
    );
    patch_short_sent_chat(client, session, peers_full, chat_id, &mut message_value).await;

    Ok((message_value, refs))
}

/// The document family a send method targets — it picks the wire
/// attributes and the media kind of the echo.
#[derive(Clone, Copy)]
pub(crate) enum MediaKind {
    Document,
    Video {
        supports_streaming: bool,
    },
    Audio,
    Voice,
    Animation,
    /// A sticker — Pyrogram's `send_sticker` uploads it as a plain document
    /// with just a filename attribute (Telegram marks it a sticker from the
    /// mime type); its file ids pack with the STICKER type.
    Sticker,
    /// A round video note — the `round_message` video attribute with
    /// `length` as both sides, and no filename attribute (Pyrogram's
    /// `send_video_note` attaches none).
    VideoNote,
}

impl MediaKind {
    /// The wire attributes Pyrogram's senders attach, in its order
    /// (`send_animation` puts Animated last).
    fn attributes(
        self,
        duration: f64,
        width: i32,
        height: i32,
        performer: Option<String>,
        title: Option<String>,
        file_name: Option<&str>,
    ) -> Vec<tl::enums::DocumentAttribute> {
        let mut attributes = Vec::new();
        match self {
            MediaKind::Document | MediaKind::Sticker => {}
            MediaKind::Video { .. } | MediaKind::Animation => {
                // send_animation hardcodes supports_streaming=true.
                let streaming = match self {
                    MediaKind::Animation => true,
                    MediaKind::Video { supports_streaming } => supports_streaming,
                    _ => false,
                };
                attributes.push(tl::enums::DocumentAttribute::Video(
                    tl::types::DocumentAttributeVideo {
                        round_message: false,
                        supports_streaming: streaming,
                        nosound: false,
                        duration,
                        w: width,
                        h: height,
                        preload_prefix_size: None,
                        video_start_ts: None,
                        video_codec: None,
                    },
                ));
            }
            MediaKind::Audio | MediaKind::Voice => {
                attributes.push(tl::enums::DocumentAttribute::Audio(
                    tl::types::DocumentAttributeAudio {
                        voice: matches!(self, MediaKind::Voice),
                        duration: duration as i32,
                        title,
                        performer,
                        waveform: None,
                    },
                ));
            }
            MediaKind::VideoNote => {
                // `round_message` is what makes the wire treat it as a video
                // note; `length` is the square side, both dimensions.
                attributes.push(tl::enums::DocumentAttribute::Video(
                    tl::types::DocumentAttributeVideo {
                        round_message: true,
                        // Pyrogram's send_video_note leaves streaming unset.
                        supports_streaming: false,
                        nosound: false,
                        duration,
                        w: width,
                        h: height,
                        preload_prefix_size: None,
                        video_start_ts: None,
                        video_codec: None,
                    },
                ));
            }
        }
        // Voice notes and video notes carry no filename attribute —
        // Pyrogram's senders never add one.
        if !matches!(self, MediaKind::Voice | MediaKind::VideoNote) {
            attributes.push(tl::enums::DocumentAttribute::Filename(
                tl::types::DocumentAttributeFilename {
                    file_name: file_name.unwrap_or_default().to_string(),
                },
            ));
        }
        if matches!(self, MediaKind::Animation) {
            attributes.push(tl::enums::DocumentAttribute::Animated);
        }
        attributes
    }

    fn kind_string(self) -> &'static str {
        match self {
            MediaKind::Document => crate::convert::MEDIA_KIND_DOCUMENT,
            MediaKind::Video { .. } => crate::convert::MEDIA_KIND_VIDEO,
            MediaKind::Audio => crate::convert::MEDIA_KIND_AUDIO,
            MediaKind::Voice => crate::convert::MEDIA_KIND_VOICE,
            MediaKind::Animation => crate::convert::MEDIA_KIND_ANIMATION,
            MediaKind::Sticker => crate::convert::MEDIA_KIND_STICKER,
            MediaKind::VideoNote => crate::convert::MEDIA_KIND_VIDEO_NOTE,
        }
    }

    /// Pyrogram's mime fallback when the file name carries no hint.
    fn mime_fallback(self) -> &'static str {
        match self {
            MediaKind::Document => "application/zip",
            MediaKind::Video { .. } | MediaKind::Animation | MediaKind::VideoNote => "video/mp4",
            MediaKind::Audio | MediaKind::Voice => "audio/mpeg",
            // Pyrogram's send_sticker defaults webp when the name has no hint.
            MediaKind::Sticker => "image/webp",
        }
    }
}

impl PyClient {
    /// The shared core of the five document-family senders (the media
    /// tier): classify the input, upload path/bytes through
    /// `upload_stream`, or hand Telegram the URL / packed file_id; attach
    /// the kind's attributes (Pyrogram's exact per-method sets); send
    /// through the common `send_media_and_echo`.
    #[allow(clippy::too_many_arguments)]
    pub(crate) async fn send_document_family(
        &self,
        chat_id: i64,
        media: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        caption: &str,
        parse_mode: &str,
        entities_json: Option<String>,
        spoiler: bool,
        ttl_seconds: Option<i32>,
        duration: f64,
        width: i32,
        height: i32,
        voice: bool,
        performer: Option<String>,
        title: Option<String>,
        force_file: bool,
        expected_file_type: i32,
        kind: MediaKind,
        disable_notification: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let caption = caption.to_string();
        let parse_mode = parse_mode.to_string();
        let what = kind.kind_string();
        let input = MediaInput::classify(&media, what)?;
        let thumb_input = match thumb {
            Some(value) => Some(MediaInput::classify(&value, "thumb")?),
            None => None,
        };
        // The caption's entity list (the Python layer's Pyrogram-dialect
        // parser) overrides the parse mode, like every other send.
        let entities = entities_from_json(entities_json.as_deref())?;

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);
        // The kind the caller named decides the attributes, no matter what
        // the media actually is (Pyrogram's senders are equally literal).
        let kind = if voice { MediaKind::Voice } else { kind };

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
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
                                format!("failed to read {what} {}: {e}", path.display()),
                            )
                        })?;
                        let name = path
                            .file_name()
                            .map(|n| n.to_string_lossy().into_owned())
                            .unwrap_or_default();
                        let attributes = kind.attributes(
                            duration,
                            width,
                            height,
                            performer,
                            title,
                            Some(file_name.as_deref().unwrap_or(&name)),
                        );
                        uploaded_document(
                            &client,
                            data,
                            file_name.unwrap_or(name),
                            kind.mime_fallback(),
                            force_file,
                            spoiler,
                            ttl_seconds,
                            thumb_file,
                            attributes,
                        )
                        .await?
                    }
                    MediaInput::Bytes(data) => {
                        let name = file_name.clone().unwrap_or_else(|| "file.bin".to_string());
                        let attributes = kind.attributes(
                            duration,
                            width,
                            height,
                            performer,
                            title,
                            file_name.as_deref(),
                        );
                        uploaded_document(
                            &client,
                            data,
                            name,
                            kind.mime_fallback(),
                            force_file,
                            spoiler,
                            ttl_seconds,
                            thumb_file,
                            attributes,
                        )
                        .await?
                    }
                    // Telegram fetches the file itself; the echo carries
                    // whatever it produced.
                    MediaInput::Url(url) => tl::enums::InputMedia::DocumentExternal(
                        tl::types::InputMediaDocumentExternal {
                            spoiler,
                            url,
                            ttl_seconds,
                            video_cover: None,
                            video_timestamp: None,
                        },
                    ),
                    // The stateless re-send: the packed file_id carries the
                    // document's identity — checked against the type this
                    // method accepts, exactly Pyrogram's error.
                    MediaInput::FileId(file_id) => {
                        let (id, access_hash, file_reference) =
                            unpack_document_file_id(&file_id, expected_file_type)?;
                        tl::enums::InputMedia::Document(tl::types::InputMediaDocument {
                            spoiler,
                            id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                                id,
                                access_hash,
                                file_reference,
                            }),
                            video_cover: None,
                            video_timestamp: None,
                            ttl_seconds,
                            query: None,
                        })
                    }
                };

                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    &caption,
                    &parse_mode,
                    entities,
                    disable_notification,
                    reply_to_message_id,
                    reply_markup,
                    kind.kind_string(),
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
