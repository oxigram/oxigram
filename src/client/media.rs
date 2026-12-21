//! Media sending: Pyrogram's input kinds, the one table of per-kind upload
//! defaults and attributes, the upload helpers (grammers' `upload_stream`),
//! and the `messages.sendMedia` core every media sender funnels through.

use std::path::PathBuf;
use std::pin::Pin;
use std::task::{Context, Poll, ready};

use grammers_client::InvocationError;
use grammers_client::client::Client;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use pyo3::types::PyAny;
use serde::Deserialize;
use serde_json::Value;
use tokio::io::{AsyncRead, ReadBuf};

use crate::client::PyClient;
use crate::client::bridge::{
    Arg, CoreResult, Schema, config_err, err_payload, flag, invocation_payload, to_py_err,
};
use crate::client::context::Ctx;
use crate::client::ephemeral::send_ephemeral;
use crate::client::markup::{ReplyMarkupArg, tl_reply_markup};
use crate::client::messaging::{
    Caption, Entity, SendOptions, generate_random_id, patch_short_sent_chat,
    resolve_mention_entities, tag_business, tl_entities,
};
use crate::convert::sent_message_json;
use crate::file_id::{
    FILE_TYPE_ANIMATION, FILE_TYPE_AUDIO, FILE_TYPE_DOCUMENT, FILE_TYPE_PHOTO, FILE_TYPE_STICKER,
    FILE_TYPE_VIDEO, FILE_TYPE_VIDEO_NOTE, FILE_TYPE_VOICE, unpack_file_id_of_type,
};

/// Media that has to be uploaded: a file on disk or bytes from Python.
pub(crate) enum Payload {
    Path(PathBuf),
    Bytes(Vec<u8>),
}

impl Payload {
    /// The caller's `file_name`, else the file's own name; `None` for
    /// unnamed bytes.
    fn name(&self, file_name: Option<String>) -> Option<String> {
        file_name.or_else(|| match self {
            Payload::Path(path) => path.file_name().map(|n| n.to_string_lossy().into_owned()),
            Payload::Bytes(_) => None,
        })
    }
}

/// One of Pyrogram's media input kinds, in its resolution order: a path
/// that exists on disk or raw bytes are uploaded, an HTTP(S) URL is
/// fetched by Telegram, and any other string is a file_id.
pub(crate) enum MediaInput {
    Local(Payload),
    Url(String),
    FileId(String),
}

impl MediaInput {
    /// Classify a Python value (`str` / `bytes`).
    pub(crate) fn classify(value: &Py<PyAny>, what: &str) -> PyResult<Self> {
        Python::attach(|py| {
            let bound = value.bind(py);
            if let Ok(text) = bound.extract::<String>() {
                if std::path::Path::new(&text).is_file() {
                    Ok(Self::Local(Payload::Path(text.into())))
                } else if text.starts_with("http://") || text.starts_with("https://") {
                    Ok(Self::Url(text))
                } else {
                    Ok(Self::FileId(text))
                }
            } else if let Ok(data) = bound.extract::<Vec<u8>>() {
                Ok(Self::Local(Payload::Bytes(data)))
            } else {
                Err(config_err(format!(
                    "{what} must be a local path, raw bytes, an HTTP(S) URL or a file_id"
                )))
            }
        })
    }

    pub(crate) fn classify_opt(value: Option<Py<PyAny>>, what: &str) -> PyResult<Option<Self>> {
        value.map(|value| Self::classify(&value, what)).transpose()
    }
}

/// What kind of media a send or edit carries. Every per-kind default —
/// echo kind, file-id type, mime fallback, unnamed-upload name, wire
/// attributes — lives on this one type.
#[derive(Clone, Copy)]
pub(crate) enum MediaKind {
    Photo,
    Document,
    Video {
        supports_streaming: bool,
    },
    Audio,
    Voice,
    Animation,
    /// Pyrogram uploads a sticker as a plain document with a filename
    /// attribute; Telegram recognizes it from the mime type.
    Sticker,
    VideoNote,
}

impl MediaKind {
    /// The kind an `InputMedia*` descriptor names (`edit_message_media`,
    /// `send_media_group`, stories).
    pub(crate) fn from_input_media(meta: &InputMediaArg) -> Option<Self> {
        Some(match meta.kind.as_str() {
            // the still photo; its video rides beside it (`live_video`)
            "photo" | "live_photo" => Self::Photo,
            "video" => Self::Video {
                // InputMediaVideo defaults it to True.
                supports_streaming: meta.supports_streaming.unwrap_or(true),
            },
            "audio" => Self::Audio,
            // InputMediaVoiceNote (past Pyrogram 2.0.106; rich messages)
            "voice" => Self::Voice,
            "animation" => Self::Animation,
            "document" => Self::Document,
            // InputMediaSticker (past Pyrogram 2.0.106; poll options)
            "sticker" => Self::Sticker,
            _ => return None,
        })
    }

    /// The kind whose file ids carry `file_type`.
    pub(crate) fn from_file_type(file_type: i32) -> Option<Self> {
        [
            Self::Photo,
            Self::Document,
            Self::Video {
                supports_streaming: false,
            },
            Self::Audio,
            Self::Voice,
            Self::Animation,
            Self::Sticker,
            Self::VideoNote,
        ]
        .into_iter()
        .find(|kind| kind.file_type() == file_type)
    }

    /// The `Message.media` value of the echo; also the input's name in
    /// error messages.
    pub(crate) fn kind_string(self) -> &'static str {
        match self {
            Self::Photo => crate::convert::MEDIA_KIND_PHOTO,
            Self::Document => crate::convert::MEDIA_KIND_DOCUMENT,
            Self::Video { .. } => crate::convert::MEDIA_KIND_VIDEO,
            Self::Audio => crate::convert::MEDIA_KIND_AUDIO,
            Self::Voice => crate::convert::MEDIA_KIND_VOICE,
            Self::Animation => crate::convert::MEDIA_KIND_ANIMATION,
            Self::Sticker => crate::convert::MEDIA_KIND_STICKER,
            Self::VideoNote => crate::convert::MEDIA_KIND_VIDEO_NOTE,
        }
    }

    /// The packed file-id type this kind re-sends, checked with Pyrogram's
    /// "Expected X, got Y file id instead" error.
    fn file_type(self) -> i32 {
        match self {
            Self::Photo => FILE_TYPE_PHOTO,
            Self::Document => FILE_TYPE_DOCUMENT,
            Self::Video { .. } => FILE_TYPE_VIDEO,
            Self::Audio => FILE_TYPE_AUDIO,
            Self::Voice => FILE_TYPE_VOICE,
            Self::Animation => FILE_TYPE_ANIMATION,
            Self::Sticker => FILE_TYPE_STICKER,
            Self::VideoNote => FILE_TYPE_VIDEO_NOTE,
        }
    }

    /// Pyrogram's mime type when the name gives no hint.
    fn mime_fallback(self) -> &'static str {
        match self {
            Self::Photo => "image/jpeg",
            Self::Document => "application/zip",
            Self::Video { .. } | Self::Animation | Self::VideoNote => "video/mp4",
            Self::Audio | Self::Voice => "audio/mpeg",
            Self::Sticker => "image/webp",
        }
    }

    /// The name unnamed bytes upload under. Photo, video, audio and
    /// document are the defaults of Pyrogram's `send_media_group`; its
    /// other senders require a named file object, so the rest follow the
    /// same pattern with the extension of the mime fallback.
    fn default_name(self) -> &'static str {
        match self {
            Self::Photo => "photo.jpg",
            Self::Document => "file.zip",
            Self::Video { .. } => "video.mp4",
            Self::Audio => "audio.mp3",
            Self::Voice => "voice.mp3",
            Self::Animation => "animation.mp4",
            Self::Sticker => "sticker.webp",
            Self::VideoNote => "video_note.mp4",
        }
    }

    /// Whether Pyrogram passes `has_spoiler` through for this kind in
    /// `edit_message_media` and `send_media_group` (its audio and document
    /// branches drop it).
    fn takes_spoiler(self) -> bool {
        matches!(self, Self::Photo | Self::Video { .. } | Self::Animation)
    }

    /// Pyrogram's attribute set for this kind, in its order.
    fn attributes(
        self,
        fields: &MediaFields,
        file_name: &str,
    ) -> Vec<tl::enums::DocumentAttribute> {
        let video = |round_message, supports_streaming| {
            tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
                round_message,
                supports_streaming,
                nosound: false,
                duration: fields.duration,
                w: fields.width,
                h: fields.height,
                preload_prefix_size: None,
                video_start_ts: None,
                video_codec: None,
            })
        };
        let mut attributes = Vec::new();
        match self {
            Self::Photo | Self::Document | Self::Sticker => {}
            Self::Video { supports_streaming } => attributes.push(video(false, supports_streaming)),
            // Pyrogram's send_animation hardcodes streaming on.
            Self::Animation => attributes.push(video(false, true)),
            // `length` is the square side, passed as both dimensions.
            Self::VideoNote => attributes.push(video(true, false)),
            Self::Audio | Self::Voice => attributes.push(tl::enums::DocumentAttribute::Audio(
                tl::types::DocumentAttributeAudio {
                    voice: matches!(self, Self::Voice),
                    duration: fields.duration as i32,
                    title: fields.title.clone(),
                    performer: fields.performer.clone(),
                    waveform: None,
                },
            )),
        }
        if !matches!(self, Self::Voice | Self::VideoNote) {
            attributes.push(tl::enums::DocumentAttribute::Filename(
                tl::types::DocumentAttributeFilename {
                    file_name: file_name.to_string(),
                },
            ));
        }
        if matches!(self, Self::Animation) {
            attributes.push(tl::enums::DocumentAttribute::Animated);
        }
        if let (Self::Sticker, Some(emoji)) = (self, &fields.emoji) {
            attributes.push(tl::enums::DocumentAttribute::Sticker(
                tl::types::DocumentAttributeSticker {
                    mask: false,
                    alt: emoji.clone(),
                    stickerset: tl::enums::InputStickerSet::Empty,
                    mask_coords: None,
                },
            ));
        }
        attributes
    }
}

/// The per-send fields of an upload; each caller fills the ones its
/// Pyrogram signature has.
#[derive(Default)]
pub(crate) struct MediaFields {
    pub file_name: Option<String>,
    pub spoiler: bool,
    pub ttl_seconds: Option<i32>,
    pub force_file: bool,
    pub duration: f64,
    pub width: i32,
    pub height: i32,
    pub performer: Option<String>,
    pub title: Option<String>,
    /// An uploaded sticker's emoji (`InputMediaSticker.emoji`).
    pub emoji: Option<String>,
    /// Called as `progress(read, total)` while the file uploads (see
    /// [`ProgressReader`]).
    pub progress: Option<Py<PyAny>>,
}

impl MediaFields {
    /// The fields of an `InputMedia*` descriptor, the spoiler dropped for
    /// kinds Pyrogram drops it on.
    pub(crate) fn from_descriptor(meta: &InputMediaArg, kind: MediaKind) -> Self {
        Self {
            file_name: meta.file_name.clone(),
            spoiler: kind.takes_spoiler() && meta.has_spoiler,
            duration: meta.duration.unwrap_or_default(),
            width: meta.width.unwrap_or(0),
            height: meta.height.unwrap_or(0),
            performer: meta.performer.clone(),
            title: meta.title.clone(),
            emoji: meta.emoji.clone(),
            ..Self::default()
        }
    }
}

/// An `InputMedia*` descriptor as the Python layer passes it: the media's
/// `kind`, its attributes, and its caption with the caption's entities.
#[derive(Deserialize)]
pub(crate) struct InputMediaArg {
    pub(crate) kind: String,
    #[serde(default)]
    supports_streaming: Option<bool>,
    #[serde(default)]
    file_name: Option<String>,
    #[serde(default, deserialize_with = "flag")]
    has_spoiler: bool,
    #[serde(default)]
    duration: Option<f64>,
    #[serde(default)]
    width: Option<i32>,
    #[serde(default)]
    height: Option<i32>,
    #[serde(default)]
    performer: Option<String>,
    #[serde(default)]
    title: Option<String>,
    #[serde(default)]
    emoji: Option<String>,
    #[serde(default)]
    pub(crate) caption: Option<String>,
    #[serde(default)]
    pub(crate) entities: Option<Vec<Entity>>,
    #[serde(default, deserialize_with = "flag")]
    pub(crate) show_caption_above_media: bool,
    /// Where a video starts playing, in seconds (`start_timestamp`).
    #[serde(default)]
    pub(crate) start_timestamp: Option<i32>,
}

/// Map an `upload_stream` failure: RPC faults arrive wrapped in
/// `io::Error`, and keep their classification when they are.
fn upload_error(e: std::io::Error) -> Value {
    e.get_ref()
        .and_then(|inner| inner.downcast_ref::<InvocationError>())
        .map(invocation_payload)
        .unwrap_or_else(|| err_payload("io", e.to_string()))
}

/// Upload progress is reported once per this many bytes read (grammers'
/// part size), and at the end.
const PROGRESS_STEP: usize = 512 * 1024;

/// A reader that reports how much of the upload it has read to a Python
/// callable, `progress(read, total)`, once per part. The callable answers
/// whether to stop: a truthy answer fails the read, ending the upload.
pub(crate) struct ProgressReader<'a, R> {
    inner: R,
    read: usize,
    reported: usize,
    total: usize,
    progress: &'a Py<PyAny>,
}

impl<'a, R> ProgressReader<'a, R> {
    pub(crate) fn new(inner: R, total: usize, progress: &'a Py<PyAny>) -> Self {
        Self {
            inner,
            read: 0,
            reported: 0,
            total,
            progress,
        }
    }
}

impl<R: AsyncRead + Unpin> AsyncRead for ProgressReader<'_, R> {
    fn poll_read(
        self: Pin<&mut Self>,
        cx: &mut Context<'_>,
        buf: &mut ReadBuf<'_>,
    ) -> Poll<std::io::Result<()>> {
        let this = self.get_mut();
        let before = buf.filled().len();
        ready!(Pin::new(&mut this.inner).poll_read(cx, buf))?;
        this.read += buf.filled().len() - before;
        let due = this.read >= this.reported + PROGRESS_STEP
            || (this.read == this.total && this.reported < this.total);
        if due {
            this.reported = this.read;
            let stop = Python::attach(|py| {
                this.progress
                    .call1(py, (this.read, this.total))
                    .and_then(|answer| answer.bind(py).is_truthy())
                    .unwrap_or(false)
            });
            if stop {
                // a failed read leaves the buffer as it was
                buf.set_filled(before);
                return Poll::Ready(Err(std::io::Error::other("the upload was stopped")));
            }
        }
        Poll::Ready(Ok(()))
    }
}

/// Upload `size` bytes from `reader`, reporting progress when asked to.
async fn upload_reader<R: AsyncRead + Unpin>(
    client: &Client,
    reader: R,
    size: usize,
    name: String,
    progress: Option<&Py<PyAny>>,
) -> std::io::Result<grammers_client::media::Uploaded> {
    match progress {
        Some(progress) => {
            let mut reader = ProgressReader::new(reader, size, progress);
            client.upload_stream(&mut reader, size, name).await
        }
        None => {
            let mut reader = reader;
            client.upload_stream(&mut reader, size, name).await
        }
    }
}

/// Stream a payload through grammers' `upload_stream`: files are read
/// asynchronously in parts, never whole into memory.
async fn upload(
    client: &Client,
    payload: Payload,
    name: String,
    what: &str,
    progress: Option<&Py<PyAny>>,
) -> Result<tl::enums::InputFile, Value> {
    let uploaded = match payload {
        Payload::Path(path) => {
            let read_err = |e: std::io::Error| {
                err_payload(
                    "io",
                    format!("failed to read {what} {}: {e}", path.display()),
                )
            };
            let file = tokio::fs::File::open(&path).await.map_err(read_err)?;
            let size = file.metadata().await.map_err(read_err)?.len() as usize;
            upload_reader(client, file, size, name, progress).await
        }
        Payload::Bytes(data) => {
            upload_reader(client, data.as_slice(), data.len(), name, progress).await
        }
    };
    uploaded.map(|u| u.raw).map_err(upload_error)
}

/// Upload a local path or bytes (chat and profile photos and videos, which
/// take no URL or file_id).
pub(crate) async fn upload_local(
    client: &Client,
    input: MediaInput,
    default_name: &str,
    what: &str,
    progress: Option<&Py<PyAny>>,
) -> Result<tl::enums::InputFile, Value> {
    let MediaInput::Local(payload) = input else {
        return Err(err_payload(
            "config",
            format!("{what} must be a local path, raw bytes or a binary file object"),
        ));
    };
    let name = payload
        .name(None)
        .unwrap_or_else(|| default_name.to_string());
    upload(client, payload, name, what, progress).await
}

/// Upload a thumbnail; Telegram fetches URL and file-id thumbs itself, so
/// those upload nothing.
async fn upload_thumb(
    client: &Client,
    thumb: Option<MediaInput>,
) -> Result<Option<tl::enums::InputFile>, Value> {
    let Some(MediaInput::Local(payload)) = thumb else {
        return Ok(None);
    };
    let name = payload
        .name(None)
        .unwrap_or_else(|| "thumb.jpg".to_string());
    upload(client, payload, name, "thumb", None).await.map(Some)
}

/// Upload a payload as `kind`: an `inputMediaUploadedPhoto`, or an
/// `inputMediaUploadedDocument` with the kind's attributes, mime type and
/// thumb.
pub(crate) async fn uploaded_media(
    client: &Client,
    kind: MediaKind,
    payload: Payload,
    thumb: Option<MediaInput>,
    mut fields: MediaFields,
) -> Result<tl::enums::InputMedia, Value> {
    let what = kind.kind_string();
    let given_name = payload.name(fields.file_name.take());

    if let MediaKind::Photo = kind {
        let name = given_name.unwrap_or_else(|| kind.default_name().to_string());
        let file = upload(client, payload, name, what, fields.progress.as_ref()).await?;
        return Ok(tl::enums::InputMedia::UploadedPhoto(
            tl::types::InputMediaUploadedPhoto {
                spoiler: fields.spoiler,
                live_photo: false,
                file,
                stickers: None,
                ttl_seconds: fields.ttl_seconds,
                video: None,
            },
        ));
    }

    // The mime is guessed from a real name only; a defaulted one would
    // just echo the fallback.
    let mime_type = given_name
        .as_deref()
        .and_then(guess_mime_type)
        .unwrap_or_else(|| kind.mime_fallback().to_string());
    let name = given_name.unwrap_or_else(|| kind.default_name().to_string());
    let attributes = kind.attributes(&fields, &name);
    let thumb = upload_thumb(client, thumb).await?;
    let file = upload(client, payload, name, what, fields.progress.as_ref()).await?;

    Ok(tl::enums::InputMedia::UploadedDocument(
        tl::types::InputMediaUploadedDocument {
            nosound_video: false,
            force_file: fields.force_file,
            spoiler: fields.spoiler,
            file,
            thumb,
            mime_type,
            attributes,
            stickers: None,
            video_cover: None,
            video_timestamp: None,
            ttl_seconds: fields.ttl_seconds,
        },
    ))
}

/// The mime type a file name's extension implies. mime_guess covers the
/// general case; the overrides are the Telegram-specific types it lacks
/// (animated `.tgs` stickers) or names with an unregistered type (`.m4a` is
/// `audio/mp4`, RFC 4337), which Telegram's clients would not recognize.
pub(crate) fn guess_mime_type(name: &str) -> Option<String> {
    let extension = std::path::Path::new(name)
        .extension()
        .and_then(|ext| ext.to_str())
        .map(str::to_ascii_lowercase);
    match extension.as_deref() {
        Some("tgs") => return Some("application/x-tgsticker".to_string()),
        Some("m4a") => return Some("audio/mp4".to_string()),
        _ => {}
    }
    mime_guess::from_path(name)
        .first()
        .map(|mime| mime.essence_str().to_string())
}

pub(crate) fn input_photo_media(
    id: i64,
    access_hash: i64,
    file_reference: Vec<u8>,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> tl::enums::InputMedia {
    tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
        spoiler,
        live_photo: false,
        id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
            id,
            access_hash,
            file_reference,
        }),
        ttl_seconds,
        video: None,
    })
}

pub(crate) fn input_document_media(
    id: i64,
    access_hash: i64,
    file_reference: Vec<u8>,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> tl::enums::InputMedia {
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

/// Re-send a packed file_id, checked against the type `kind` accepts.
pub(crate) fn file_id_media(
    file_id: &str,
    kind: MediaKind,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> Result<tl::enums::InputMedia, Value> {
    let (id, access_hash, file_reference) = unpack_file_id_of_type(file_id, kind.file_type())?;
    Ok(match kind {
        MediaKind::Photo => {
            input_photo_media(id, access_hash, file_reference, spoiler, ttl_seconds)
        }
        _ => input_document_media(id, access_hash, file_reference, spoiler, ttl_seconds),
    })
}

/// A URL Telegram fetches itself.
pub(crate) fn external_media(
    kind: MediaKind,
    url: String,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> tl::enums::InputMedia {
    match kind {
        MediaKind::Photo => {
            tl::enums::InputMedia::PhotoExternal(tl::types::InputMediaPhotoExternal {
                spoiler,
                url,
                ttl_seconds,
            })
        }
        _ => tl::enums::InputMedia::DocumentExternal(tl::types::InputMediaDocumentExternal {
            spoiler,
            url,
            ttl_seconds,
            video_cover: None,
            video_timestamp: None,
        }),
    }
}

/// Upload `input` with `messages.uploadMedia` and reference the photo or
/// document it returns (needed for edits and albums); `business` uploads
/// it for a send through that business connection.
pub(crate) async fn reupload_reference(
    client: &Client,
    peer: &tl::enums::InputPeer,
    input: tl::enums::InputMedia,
    spoiler: bool,
    business: Option<&str>,
) -> Result<tl::enums::InputMedia, Value> {
    let reply = client
        .invoke(&tl::functions::messages::UploadMedia {
            business_connection_id: business.map(str::to_string),
            peer: peer.clone(),
            media: input,
        })
        .await
        .map_err(|e| invocation_payload(&e))?;

    let empty = |what: &str| {
        err_payload(
            "media_invalid",
            format!("the uploaded {what} came back empty"),
        )
    };
    match reply {
        tl::enums::MessageMedia::Photo(p) => match p.photo {
            Some(tl::enums::Photo::Photo(photo)) => Ok(input_photo_media(
                photo.id,
                photo.access_hash,
                photo.file_reference,
                spoiler,
                None,
            )),
            _ => Err(empty("photo")),
        },
        tl::enums::MessageMedia::Document(d) => match d.document {
            Some(tl::enums::Document::Document(document)) => Ok(input_document_media(
                document.id,
                document.access_hash,
                document.file_reference,
                spoiler,
                None,
            )),
            _ => Err(empty("document")),
        },
        _ => Err(err_payload(
            "media_invalid",
            "the upload replied with no usable media",
        )),
    }
}

/// A video's cover and start, past Pyrogram 2.0.106: the photo shown
/// before it plays (`cover`) and where it starts playing, in seconds
/// (`start_timestamp`).
#[derive(Default)]
pub(crate) struct VideoStart {
    pub cover: Option<MediaInput>,
    pub timestamp: Option<i32>,
}

impl VideoStart {
    /// Set the cover and start on the video `media` sends, uploading the
    /// cover first (a photo file_id needs no upload). Nothing to set costs
    /// nothing.
    pub(crate) async fn apply(
        self,
        ctx: &Ctx,
        chat_id: i64,
        media: &mut tl::enums::InputMedia,
        business: Option<&str>,
    ) -> CoreResult<()> {
        if self.cover.is_none() && self.timestamp.is_none() {
            return Ok(());
        }
        let peer: Option<tl::enums::InputPeer> = match self.cover {
            Some(_) => Some(ctx.peer_ref(chat_id).await?.into()),
            None => None,
        };
        self.apply_to(ctx, peer.as_ref(), media, business).await
    }

    /// [`Self::apply`] with the cover uploaded to `peer` (needed when
    /// there is a cover).
    pub(crate) async fn apply_to(
        self,
        ctx: &Ctx,
        peer: Option<&tl::enums::InputPeer>,
        media: &mut tl::enums::InputMedia,
        business: Option<&str>,
    ) -> CoreResult<()> {
        let cover = match (self.cover, peer) {
            (Some(cover), Some(peer)) => {
                Some(cover_photo(&ctx.client, peer, cover, business).await?)
            }
            _ => None,
        };
        set_video_start(media, cover, self.timestamp);
        Ok(())
    }
}

/// A video cover as the `InputPhoto` the wire wants: a photo file_id as
/// is, an upload or a URL through `messages.uploadMedia`.
async fn cover_photo(
    client: &Client,
    peer: &tl::enums::InputPeer,
    cover: MediaInput,
    business: Option<&str>,
) -> Result<tl::enums::InputPhoto, Value> {
    let photo = MediaKind::Photo;
    let media = match cover {
        MediaInput::FileId(file_id) => file_id_media(&file_id, photo, false, None)?,
        MediaInput::Url(url) => {
            let external = external_media(photo, url, false, None);
            reupload_reference(client, peer, external, false, business).await?
        }
        MediaInput::Local(payload) => {
            let fields = MediaFields::default();
            let upload = uploaded_media(client, photo, payload, None, fields).await?;
            reupload_reference(client, peer, upload, false, business).await?
        }
    };
    match media {
        tl::enums::InputMedia::Photo(photo) => Ok(photo.id),
        _ => Err(err_payload(
            "media_invalid",
            "the video cover is not a photo",
        )),
    }
}

/// Put a cover and a start on a video's input media (no other media take
/// them).
pub(crate) fn set_video_start(
    media: &mut tl::enums::InputMedia,
    cover: Option<tl::enums::InputPhoto>,
    timestamp: Option<i32>,
) {
    use tl::enums::InputMedia as M;
    let (video_cover, video_timestamp) = match media {
        M::UploadedDocument(d) => (&mut d.video_cover, &mut d.video_timestamp),
        M::Document(d) => (&mut d.video_cover, &mut d.video_timestamp),
        M::DocumentExternal(d) => (&mut d.video_cover, &mut d.video_timestamp),
        _ => return,
    };
    *video_cover = cover;
    *video_timestamp = timestamp;
}

/// A live photo's still and video as the Python layer passes them; a
/// live photo can't be sent by URL, so neither may be one.
pub(crate) fn classify_live_photo(
    photo: &Py<PyAny>,
    video: &Py<PyAny>,
) -> PyResult<(MediaInput, MediaInput)> {
    let photo = MediaInput::classify(photo, "photo")?;
    let video = MediaInput::classify(video, "live photo video")?;
    if matches!(photo, MediaInput::Url(_)) || matches!(video, MediaInput::Url(_)) {
        return Err(config_err("live photos can't be sent by URL"));
    }
    Ok((photo, video))
}

/// The video of a live photo as the `InputDocument` the photo media
/// carries: a video file_id as is, an upload through `messages.uploadMedia`
/// (named and followed as `fields` say).
pub(crate) async fn live_photo_video(
    ctx: &Ctx,
    peer: &tl::enums::InputPeer,
    video: MediaInput,
    fields: MediaFields,
    business: Option<&str>,
) -> CoreResult<tl::enums::InputDocument> {
    let kind = MediaKind::Video {
        supports_streaming: false,
    };
    let media = match video {
        MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
        MediaInput::Url(_) => {
            return Err(err_payload("config", "live photos can't be sent by URL"));
        }
        MediaInput::Local(payload) => {
            let upload = uploaded_media(&ctx.client, kind, payload, None, fields).await?;
            reupload_reference(&ctx.client, peer, upload, false, business).await?
        }
    };
    match media {
        tl::enums::InputMedia::Document(document) => Ok(document.id),
        _ => Err(err_payload(
            "media_invalid",
            "the live photo's video is not a video",
        )),
    }
}

/// Make photo media a live photo playing `video` (other media are left
/// as they are).
pub(crate) fn set_live_photo(media: &mut tl::enums::InputMedia, video: tl::enums::InputDocument) {
    match media {
        tl::enums::InputMedia::UploadedPhoto(photo) => {
            photo.live_photo = true;
            photo.video = Some(video);
        }
        tl::enums::InputMedia::Photo(photo) => {
            photo.live_photo = true;
            photo.video = Some(video);
        }
        _ => {}
    }
}

/// The new media of an edit, parsed from its `InputMedia*` descriptor: a
/// live photo's video (`live_video`) and a video's `cover` beside it.
pub(crate) struct EditMedia {
    kind: MediaKind,
    input: MediaInput,
    thumb: Option<MediaInput>,
    fields: MediaFields,
    video_start: VideoStart,
    live_video: Option<MediaInput>,
    /// Show the caption above the media (`show_caption_above_media`).
    pub invert_media: bool,
}

impl EditMedia {
    pub(crate) fn parse(
        media: &Py<PyAny>,
        meta: InputMediaArg,
        thumb: Option<Py<PyAny>>,
        cover: Option<Py<PyAny>>,
        live_video: Option<Py<PyAny>>,
    ) -> PyResult<Self> {
        let kind = MediaKind::from_input_media(&meta)
            .ok_or_else(|| config_err(format!("unknown InputMedia kind {:?}", meta.kind)))?;
        let (input, live_video) = if meta.kind == "live_photo" {
            let video = live_video.ok_or_else(|| config_err("a live photo needs its video"))?;
            let (photo, video) = classify_live_photo(media, &video)?;
            (photo, Some(video))
        } else {
            (MediaInput::classify(media, kind.kind_string())?, None)
        };
        Ok(Self {
            kind,
            input,
            thumb: MediaInput::classify_opt(thumb, "thumb")?,
            fields: MediaFields::from_descriptor(&meta, kind),
            video_start: VideoStart {
                cover: MediaInput::classify_opt(cover, "cover")?,
                timestamp: meta.start_timestamp,
            },
            live_video,
            invert_media: meta.show_caption_above_media,
        })
    }

    /// The media to put in the message: uploads go through
    /// `messages.uploadMedia` to `peer` (an edit needs server-side media),
    /// URLs are fetched by Telegram, and file ids are sent as is (without a
    /// spoiler, as in Pyrogram).
    pub(crate) async fn resolve(
        self,
        ctx: &Ctx,
        peer: &tl::enums::InputPeer,
        business: Option<&str>,
    ) -> CoreResult<tl::enums::InputMedia> {
        let Self {
            kind,
            input,
            thumb,
            fields,
            video_start,
            live_video,
            ..
        } = self;
        let spoiler = fields.spoiler;
        let mut media = match input {
            MediaInput::Local(payload) => {
                let upload = uploaded_media(&ctx.client, kind, payload, thumb, fields).await?;
                reupload_reference(&ctx.client, peer, upload, spoiler, business).await?
            }
            MediaInput::Url(url) => external_media(kind, url, spoiler, None),
            // Pyrogram's file-id branches set no spoiler.
            MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
        };
        video_start
            .apply_to(ctx, Some(peer), &mut media, business)
            .await?;
        if let Some(video) = live_video {
            let fields = MediaFields::default();
            let video = live_photo_video(ctx, peer, video, fields, business).await?;
            set_live_photo(&mut media, video);
        }
        Ok(media)
    }
}

/// One album member as the Python layer passes it: the media, its thumb,
/// and its `InputMedia*` descriptor.
pub(crate) type AlbumItem = (Py<PyAny>, Option<Py<PyAny>>, Arg<InputMediaArg>);

/// One album member, its descriptor parsed out of the `InputMedia*`.
pub(crate) struct GroupItem {
    pub input: MediaInput,
    pub video_start: VideoStart,
    pub thumb: Option<MediaInput>,
    pub kind: MediaKind,
    pub fields: MediaFields,
    pub caption: String,
    pub entities: Vec<tl::enums::MessageEntity>,
    /// A live photo's video (`InputMediaLivePhoto`).
    pub live_video: Option<MediaInput>,
}

impl GroupItem {
    /// Parse the members of an album (or of paid media) out of their
    /// `(media, thumb, meta)` tuples; `covers`, when given, holds each
    /// member's video cover (or `None`), in order, and `live_videos` each
    /// live photo member's video. A member of a kind `allowed` refuses is
    /// an error naming `method`.
    pub(crate) fn parse_all(
        items: Vec<AlbumItem>,
        covers: Option<Vec<Option<Py<PyAny>>>>,
        live_videos: Option<Vec<Option<Py<PyAny>>>>,
        method: &str,
        allowed: impl Fn(MediaKind) -> bool,
    ) -> PyResult<Vec<Self>> {
        let mut covers = covers.unwrap_or_default().into_iter();
        let mut live_videos = live_videos.unwrap_or_default().into_iter();
        let mut members = Vec::with_capacity(items.len());
        for (media, thumb, Arg(meta)) in items {
            let live_video = live_videos.next().flatten();
            let (input, live_video) = if meta.kind == "live_photo" {
                let video = live_video.ok_or_else(|| config_err("a live photo needs its video"))?;
                let (photo, video) = classify_live_photo(&media, &video)?;
                (Some(photo), Some(video))
            } else {
                (None, None)
            };
            let video_start = VideoStart {
                cover: MediaInput::classify_opt(covers.next().flatten(), "cover")?,
                timestamp: meta.start_timestamp,
            };
            let kind = MediaKind::from_input_media(&meta)
                .filter(|&kind| allowed(kind))
                .ok_or_else(|| {
                    config_err(format!(
                        "{:?} is not a supported type for {method}",
                        meta.kind
                    ))
                })?;
            let input = match input {
                Some(input) => input,
                None => MediaInput::classify(&media, kind.kind_string())?,
            };
            members.push(Self {
                input,
                video_start,
                thumb: MediaInput::classify_opt(thumb, "thumb")?,
                kind,
                fields: MediaFields::from_descriptor(&meta, kind),
                caption: meta.caption.unwrap_or_default(),
                entities: tl_entities(meta.entities.map(Arg))?,
                live_video,
            });
        }
        Ok(members)
    }
}

/// Resolve one album member to sendable media. Albums need server-side
/// media, so files, bytes and URLs go through `messages.uploadMedia` first;
/// file ids are sent as-is, without a spoiler. A video's cover and start
/// go on the media sent.
pub(crate) async fn group_item_media(
    ctx: &Ctx,
    chat_id: i64,
    peer: &tl::enums::InputPeer,
    item: GroupItem,
    business: Option<&str>,
) -> CoreResult<tl::enums::InputMedia> {
    let GroupItem {
        input,
        video_start,
        thumb,
        kind,
        fields,
        live_video,
        ..
    } = item;
    let client = &ctx.client;
    let spoiler = fields.spoiler;
    let mut media = match input {
        MediaInput::FileId(file_id) => file_id_media(&file_id, kind, false, None)?,
        MediaInput::Url(url) => {
            let external = external_media(kind, url, spoiler, None);
            reupload_reference(client, peer, external, spoiler, business).await?
        }
        MediaInput::Local(payload) => {
            let upload = uploaded_media(client, kind, payload, thumb, fields).await?;
            reupload_reference(client, peer, upload, spoiler, business).await?
        }
    };
    video_start
        .apply(ctx, chat_id, &mut media, business)
        .await?;
    if let Some(video) = live_video {
        let video = live_photo_video(ctx, peer, video, MediaFields::default(), business).await?;
        set_live_photo(&mut media, video);
    }
    Ok(media)
}

/// Send media with `messages.sendMedia` and build the schema message from the
/// echo.
pub(crate) async fn send_media_and_echo(
    ctx: &Ctx,
    chat_id: i64,
    media: tl::enums::InputMedia,
    media_kind: &'static str,
    caption: Caption,
    options: SendOptions,
    reply_markup: Option<tl::enums::ReplyMarkup>,
) -> CoreResult<Value> {
    if let Some(ephemeral) = &options.ephemeral {
        let media = Some(media);
        return send_ephemeral(
            ctx,
            chat_id,
            ephemeral,
            caption,
            media,
            reply_markup,
            None,
            &options,
        )
        .await;
    }
    let peer_ref = ctx.peer_ref(chat_id).await?;

    let entities = resolve_mention_entities(&ctx.session, caption.entities).await;

    let random_id = generate_random_id();
    let request = tl::functions::messages::SendMedia {
        silent: options.silent,
        background: false,
        clear_draft: false,
        noforwards: options.noforwards,
        update_stickersets_order: false,
        invert_media: options.invert_media,
        allow_paid_floodskip: options.paid_floodskip,
        peer: peer_ref.into(),
        reply_to: options.input_reply_to(ctx).await?,
        media,
        message: caption.text.clone(),
        random_id,
        reply_markup,
        entities,
        schedule_date: options.schedule_date,
        schedule_repeat_period: None,
        send_as: None,
        quick_reply_shortcut: None,
        effect: options.effect,
        allow_paid_stars: options.paid_stars,
        suggested_post: options.suggested_post.clone(),
    };
    let updates = ctx.invoke_as(options.business(), request).await?;

    // Short-sent private echoes carry no peer list; the patch fills the chat.
    ctx.ingest_updates(&updates).await;
    let mut message_value = sent_message_json(
        &updates,
        chat_id,
        &caption.text,
        options.reply_to_message_id(),
        random_id,
        Some(media_kind),
    );
    patch_short_sent_chat(ctx, chat_id, &mut message_value).await;
    tag_business(&mut message_value, options.business());

    Ok(message_value)
}

/// The Python arguments of a single-media sender.
pub(crate) struct MediaSend {
    pub media: Py<PyAny>,
    pub thumb: Option<Py<PyAny>>,
    pub caption: String,
    pub entities: Option<Arg<Vec<Entity>>>,
    pub fields: MediaFields,
    /// A video's cover and start (`send_video`).
    pub video_start: VideoStart,
}

impl MediaSend {
    pub(crate) fn new(media: Py<PyAny>) -> Self {
        Self {
            media,
            thumb: None,
            caption: String::new(),
            entities: None,
            fields: MediaFields::default(),
            video_start: VideoStart::default(),
        }
    }
}

impl PyClient {
    /// The shared body of the single-media senders: upload a path or
    /// bytes, hand Telegram a URL, or re-send a file_id of the kind's type.
    pub(crate) async fn send_media_message(
        &self,
        chat_id: i64,
        kind: MediaKind,
        doc: MediaSend,
        options: SendOptions,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let MediaSend {
            media,
            thumb,
            caption,
            entities,
            fields,
            video_start,
        } = doc;
        let what = kind.kind_string();
        let input = MediaInput::classify(&media, what)?;
        // Pyrogram's video-note resolution has no URL branch: the URL
        // reaches its file-id decoder and fails there.
        if let (MediaKind::VideoNote, MediaInput::Url(_)) = (kind, &input) {
            return Err(to_py_err(err_payload(
                "invalid_file_id",
                "Failed to decode the video_note. The value does not represent an existing \
                 local file or valid file id.",
            )));
        }
        let thumb = MediaInput::classify_opt(thumb, "thumb")?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let (spoiler, ttl_seconds) = (fields.spoiler, fields.ttl_seconds);
            let mut media = match input {
                MediaInput::Local(payload) => {
                    uploaded_media(&ctx.client, kind, payload, thumb, fields).await?
                }
                MediaInput::Url(url) => external_media(kind, url, spoiler, ttl_seconds),
                MediaInput::FileId(file_id) => file_id_media(&file_id, kind, spoiler, ttl_seconds)?,
            };
            video_start
                .apply(&ctx, chat_id, &mut media, options.business())
                .await?;

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                what,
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

#[cfg(test)]
mod tests {
    #[test]
    fn mime_types_cover_telegram_formats() {
        use super::guess_mime_type;
        let guess = guess_mime_type;
        assert_eq!(
            guess("anim.tgs").as_deref(),
            Some("application/x-tgsticker")
        );
        assert_eq!(
            guess("ANIM.TGS").as_deref(),
            Some("application/x-tgsticker")
        );
        assert_eq!(guess("song.m4a").as_deref(), Some("audio/mp4"));
        assert_eq!(guess("sticker.webm").as_deref(), Some("video/webm"));
        assert_eq!(guess("sticker.webp").as_deref(), Some("image/webp"));
        assert_eq!(guess("voice.ogg").as_deref(), Some("audio/ogg"));
        assert_eq!(guess("voice.oga").as_deref(), Some("audio/ogg"));
        assert_eq!(guess("voice.opus").as_deref(), Some("audio/ogg"));
        assert_eq!(guess("clip.mp4").as_deref(), Some("video/mp4"));
        assert_eq!(guess("no_extension"), None);
    }

    /// Read everything through a `ProgressReader` whose Python callable
    /// records `(read, total)` and answers `stop_at <= read`.
    fn read_with_progress(data: &[u8], stop_at: usize) -> (std::io::Result<Vec<u8>>, String) {
        use tokio::io::AsyncReadExt;

        Python::initialize();
        let progress = Python::attach(|py| {
            py.eval(
                &std::ffi::CString::new(format!(
                    "(lambda calls: (calls, lambda r, t: calls.append((r, t)) or r >= {stop_at}))([])"
                ))
                .unwrap(),
                None,
                None,
            )
            .unwrap()
            .unbind()
        });
        let (calls, callback): (Py<PyAny>, Py<PyAny>) =
            Python::attach(|py| progress.extract(py).unwrap());
        let read = tokio::runtime::Builder::new_current_thread()
            .build()
            .unwrap()
            .block_on(async {
                let mut reader = ProgressReader::new(data, data.len(), &callback);
                let mut out = Vec::new();
                reader.read_to_end(&mut out).await.map(|_| out)
            });
        let calls = Python::attach(|py| calls.bind(py).repr().unwrap().to_string());
        (read, calls)
    }

    #[test]
    fn upload_progress_is_reported_per_part_and_can_stop() {
        let data = vec![7u8; PROGRESS_STEP * 2 + 10];
        let (read, calls) = read_with_progress(&data, usize::MAX);
        assert_eq!(read.unwrap(), data);
        let total = data.len();
        assert_eq!(
            calls,
            format!(
                "[({PROGRESS_STEP}, {total}), ({}, {total}), ({total}, {total})]",
                PROGRESS_STEP * 2
            )
        );

        let (read, calls) = read_with_progress(&data, PROGRESS_STEP);
        assert_eq!(read.unwrap_err().to_string(), "the upload was stopped");
        assert_eq!(calls, format!("[({PROGRESS_STEP}, {total})]"));
    }
    use super::*;
    use tl::enums::DocumentAttribute as Attr;

    fn attributes(kind: MediaKind) -> Vec<Attr> {
        let fields = MediaFields {
            duration: 3.0,
            width: 240,
            height: 240,
            ..MediaFields::default()
        };
        kind.attributes(&fields, "clip.mp4")
    }

    #[test]
    fn animation_streams_and_ends_with_animated() {
        match attributes(MediaKind::Animation).as_slice() {
            [Attr::Video(video), Attr::Filename(name), Attr::Animated] => {
                assert!(video.supports_streaming && !video.round_message);
                assert_eq!(name.file_name, "clip.mp4");
            }
            other => panic!("unexpected attributes: {other:?}"),
        }
    }

    #[test]
    fn voice_and_video_notes_carry_no_filename() {
        match attributes(MediaKind::Voice).as_slice() {
            [Attr::Audio(audio)] => assert!(audio.voice && audio.duration == 3),
            other => panic!("unexpected attributes: {other:?}"),
        }
        match attributes(MediaKind::VideoNote).as_slice() {
            [Attr::Video(video)] => {
                assert!(video.round_message && !video.supports_streaming);
                assert_eq!((video.w, video.h), (240, 240));
            }
            other => panic!("unexpected attributes: {other:?}"),
        }
    }

    #[test]
    fn documents_and_stickers_carry_only_the_filename() {
        for kind in [MediaKind::Document, MediaKind::Sticker] {
            assert!(matches!(attributes(kind).as_slice(), [Attr::Filename(_)]));
        }
    }

    #[test]
    fn uploaded_stickers_carry_their_emoji() {
        let fields = MediaFields {
            emoji: Some("🙂".into()),
            ..MediaFields::default()
        };
        match MediaKind::Sticker.attributes(&fields, "s.webp").as_slice() {
            [Attr::Filename(_), Attr::Sticker(sticker)] => assert_eq!(sticker.alt, "🙂"),
            other => panic!("unexpected attributes: {other:?}"),
        }
    }

    #[test]
    fn file_types_map_back_to_their_kind() {
        for kind in [
            MediaKind::Photo,
            MediaKind::Document,
            MediaKind::Audio,
            MediaKind::Voice,
            MediaKind::Animation,
            MediaKind::Sticker,
            MediaKind::VideoNote,
        ] {
            let back = MediaKind::from_file_type(kind.file_type()).map(MediaKind::kind_string);
            assert_eq!(back, Some(kind.kind_string()));
        }
        assert_eq!(
            MediaKind::from_file_type(-1).map(MediaKind::kind_string),
            None
        );
    }

    /// A cover and a start go on video documents of every input form, and
    /// on nothing else.
    #[test]
    fn video_starts_go_on_video_documents_only() {
        let cover = || {
            Some(tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                id: 1,
                access_hash: 2,
                file_reference: Vec::new(),
            }))
        };
        let mut by_id = input_document_media(5, 6, Vec::new(), false, None);
        set_video_start(&mut by_id, cover(), Some(30));
        let tl::enums::InputMedia::Document(document) = by_id else {
            panic!("not a document");
        };
        assert!(document.video_cover.is_some());
        assert_eq!(document.video_timestamp, Some(30));

        let video = MediaKind::Video {
            supports_streaming: true,
        };
        let mut by_url = external_media(video, "https://a.example/v.mp4".into(), false, None);
        set_video_start(&mut by_url, None, Some(4));
        let tl::enums::InputMedia::DocumentExternal(external) = by_url else {
            panic!("not an external document");
        };
        assert!(external.video_cover.is_none());
        assert_eq!(external.video_timestamp, Some(4));

        let mut photo = input_photo_media(5, 6, Vec::new(), false, None);
        set_video_start(&mut photo, cover(), Some(30));
        assert!(matches!(photo, tl::enums::InputMedia::Photo(_)));

        let meta = serde_json::from_value::<InputMediaArg>(
            serde_json::json!({"kind": "video", "start_timestamp": 12}),
        )
        .unwrap();
        assert_eq!(meta.start_timestamp, Some(12));
    }

    #[test]
    fn descriptor_drops_spoiler_where_pyrogram_does() {
        let descriptor =
            |value| serde_json::from_value::<InputMediaArg>(value).expect("a descriptor");
        let meta = descriptor(serde_json::json!({"kind": "audio", "has_spoiler": true}));
        let kind = MediaKind::from_input_media(&meta).unwrap();
        assert!(!MediaFields::from_descriptor(&meta, kind).spoiler);
        let meta = descriptor(serde_json::json!({"kind": "video", "has_spoiler": true}));
        let kind = MediaKind::from_input_media(&meta).unwrap();
        assert!(matches!(
            kind,
            MediaKind::Video {
                supports_streaming: true
            }
        ));
        assert!(MediaFields::from_descriptor(&meta, kind).spoiler);
    }

    #[test]
    fn live_photos_carry_their_video_on_the_photo() {
        let video = || {
            tl::enums::InputDocument::Document(tl::types::InputDocument {
                id: 7,
                access_hash: 8,
                file_reference: Vec::new(),
            })
        };
        let mut photo = input_photo_media(5, 6, Vec::new(), true, None);
        set_live_photo(&mut photo, video());
        let tl::enums::InputMedia::Photo(photo) = photo else {
            panic!("not a photo");
        };
        assert!(photo.live_photo && photo.spoiler && photo.video.is_some());

        let mut document = input_document_media(5, 6, Vec::new(), false, None);
        set_live_photo(&mut document, video());
        assert!(matches!(document, tl::enums::InputMedia::Document(_)));

        let meta =
            serde_json::from_value::<InputMediaArg>(serde_json::json!({"kind": "live_photo"}))
                .unwrap();
        assert!(matches!(
            MediaKind::from_input_media(&meta),
            Some(MediaKind::Photo)
        ));
    }

    #[test]
    fn live_photos_refuse_urls_and_need_their_video() {
        Python::initialize();
        let (url, file_id, meta) = Python::attach(|py| {
            let text = |value: &str| pyo3::types::PyString::new(py, value).into_any().unbind();
            let meta = pyo3::types::PyDict::new(py);
            meta.set_item("kind", "live_photo").unwrap();
            (
                text("https://example.com/p.jpg"),
                text("not-a-path-but-a-file-id"),
                meta.into_any().unbind(),
            )
        });
        let refused = classify_live_photo(&url, &file_id).err().unwrap();
        assert!(refused.to_string().contains("URL"));
        assert!(classify_live_photo(&file_id, &file_id).is_ok());

        let item = || -> AlbumItem {
            Python::attach(|py| {
                (
                    file_id.clone_ref(py),
                    None,
                    meta.bind(py).extract().unwrap(),
                )
            })
        };
        let missing = GroupItem::parse_all(vec![item()], None, None, "send_media_group", |_| true);
        assert!(
            missing
                .err()
                .unwrap()
                .to_string()
                .contains("needs its video")
        );
        let video = Python::attach(|py| Some(vec![Some(file_id.clone_ref(py))]));
        let members =
            GroupItem::parse_all(vec![item()], None, video, "send_media_group", |_| true).unwrap();
        assert!(matches!(members[0].kind, MediaKind::Photo));
        assert!(matches!(members[0].live_video, Some(MediaInput::FileId(_))));
    }
}
