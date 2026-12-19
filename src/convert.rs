//! Pure translation functions: grammers types → schema JSON.
//!
//! Everything here is side-effect free and independent of the client state, so
//! the schema can be unit-tested and golden-filed without a Telegram connection.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_client::update::{CallbackQuery, InlineQuery, Update};
use grammers_session::types::{PeerId, PeerKind};
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::{json, Value};

use crate::file_id::{
    b64_urlsafe_encode, pack_document_file_id, pack_document_unique_id, pack_photo_file_id,
    pack_thumbnail_file_id, FILE_TYPE_ANIMATION, FILE_TYPE_AUDIO, FILE_TYPE_DOCUMENT,
    FILE_TYPE_STICKER, FILE_TYPE_THUMBNAIL, FILE_TYPE_VIDEO, FILE_TYPE_VIDEO_NOTE, FILE_TYPE_VOICE,
};

pub const SCHEMA_VERSION: i32 = 1;

/// The schema values of `Message.media`: Pyrogram's `MessageMediaType`
/// values, one per parsed kind.
pub const MEDIA_KIND_PHOTO: &str = "photo";
pub const MEDIA_KIND_WEB_PAGE: &str = "web_page";

/// The schema values of `Message.media` for the document media tier —
/// Pyrogram's `MessageMediaType` values, one per parsed kind.
pub const MEDIA_KIND_VIDEO: &str = "video";
pub const MEDIA_KIND_VOICE: &str = "voice";
pub const MEDIA_KIND_AUDIO: &str = "audio";
pub const MEDIA_KIND_ANIMATION: &str = "animation";
pub const MEDIA_KIND_DOCUMENT: &str = "document";
pub const MEDIA_KIND_STICKER: &str = "sticker";
pub const MEDIA_KIND_VIDEO_NOTE: &str = "video_note";

/// The schema value of `Message.media` for polls — Pyrogram's
/// `MessageMediaType.POLL` (`"poll"`).
pub const MEDIA_KIND_POLL: &str = "poll";

/// The schema values of `Message.media` for the geo/contact tier —
/// Pyrogram's `MessageMediaType` values (the live sibling `GeoLive` stays
/// unparsed, exactly like Pyrogram's `Message._parse`, which has no branch
/// for it).
pub const MEDIA_KIND_LOCATION: &str = "location";
pub const MEDIA_KIND_VENUE: &str = "venue";
pub const MEDIA_KIND_CONTACT: &str = "contact";
pub const MEDIA_KIND_DICE: &str = "dice";
pub const MEDIA_KIND_GAME: &str = "game";

/// The schema values of `Poll.type` — Pyrogram's `PollType`.
pub const POLL_TYPE_QUIZ: &str = "quiz";
pub const POLL_TYPE_REGULAR: &str = "regular";

/// Pyrogram `ChatMemberStatus` values.
pub const MEMBER_STATUS_OWNER: &str = "owner";
pub const MEMBER_STATUS_ADMIN: &str = "administrator";
pub const MEMBER_STATUS_MEMBER: &str = "member";
pub const MEMBER_STATUS_RESTRICTED: &str = "restricted";
pub const MEMBER_STATUS_LEFT: &str = "left";
pub const MEMBER_STATUS_BANNED: &str = "banned";

fn versioned(mut v: Value) -> Value {
    if let Value::Object(map) = &mut v {
        map.insert("v".into(), json!(SCHEMA_VERSION));
    }
    v
}

/// Materialize a schema `Value` tree as Python objects — the direct-dict hot
/// path of `next_update`: the same schema v1 envelopes
/// the JSON strings carry, crossed as dicts instead of serialize-then-parse.
pub fn value_to_pyobject(py: Python<'_>, value: &Value) -> Py<PyAny> {
    use pyo3::conversion::IntoPyObject;

    match value {
        Value::Null => py.None().into_pyobject(py).unwrap().into_any().unbind(),
        Value::Bool(b) => pyo3::types::PyBool::new(py, *b)
            .to_owned()
            .into_any()
            .unbind(),
        Value::Number(number) => {
            if let Some(int) = number.as_i64() {
                int.into_pyobject(py).unwrap().into_any().unbind()
            } else if let Some(uint) = number.as_u64() {
                uint.into_pyobject(py).unwrap().into_any().unbind()
            } else {
                number
                    .as_f64()
                    .unwrap_or_default()
                    .into_pyobject(py)
                    .unwrap()
                    .into_any()
                    .unbind()
            }
        }
        Value::String(text) => text.into_pyobject(py).unwrap().into_any().unbind(),
        Value::Array(items) => {
            let entries: Vec<Py<PyAny>> = items
                .iter()
                .map(|item| value_to_pyobject(py, item))
                .collect();
            pyo3::types::PyList::new(py, entries)
                .unwrap()
                .into_any()
                .unbind()
        }
        Value::Object(map) => {
            let dict = pyo3::types::PyDict::new(py);
            for (key, item) in map {
                dict.set_item(key, value_to_pyobject(py, item)).unwrap();
            }
            dict.into_any().unbind()
        }
    }
}

/// A `Peer::User` as schema `user`.
pub fn user_json(user: &User) -> Value {
    versioned(json!({
        "id": user.id().bot_api_dialog_id().unwrap_or(0),
        "is_bot": user.is_bot(),
        "is_self": user.is_self(),
        "first_name": user.first_name(),
        "last_name": user.last_name(),
        "username": user.username(),
        "language_code": user.lang_code(),
        // Pyrogram contract: `dc_id` is the datacenter of the profile photo,
        // so it is only known when the user actually has one.
        "dc_id": user.photo().map(|photo| photo.dc_id),
    }))
}

/// Any `Peer` as schema `chat` (pyrogram `ChatType` values).
pub fn peer_json(peer: &Peer) -> Value {
    let chat_type = match peer {
        Peer::User(user) => {
            if user.is_bot() {
                "bot"
            } else {
                "private"
            }
        }
        Peer::Group(group) => {
            if group.id().kind() == PeerKind::Channel {
                // channel-backed "group" == megagroup == supergroup
                "supergroup"
            } else {
                "group"
            }
        }
        Peer::Channel(_) => "channel",
    };

    let (title, username, first_name, last_name) = match peer {
        Peer::User(user) => (None, user.username(), user.first_name(), user.last_name()),
        Peer::Group(group) => (group.title(), group.username(), None, None),
        Peer::Channel(channel) => (Some(channel.title()), channel.username(), None, None),
    };

    versioned(json!({
        "id": peer.id().bot_api_dialog_id().unwrap_or(0),
        "type": chat_type,
        "title": title,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
    }))
}

/// A message's raw TL media fields, split into the parts the per-kind
/// builders read.
struct DocumentParts<'a> {
    doc: &'a tl::types::Document,
    video: Option<&'a tl::types::DocumentAttributeVideo>,
    audio: Option<&'a tl::types::DocumentAttributeAudio>,
    sticker: Option<&'a tl::types::DocumentAttributeSticker>,
    file_name: Option<&'a str>,
}

fn document_parts(doc: &tl::types::Document) -> DocumentParts<'_> {
    let mut parts = DocumentParts {
        doc,
        video: None,
        audio: None,
        sticker: None,
        file_name: None,
    };
    for attribute in &doc.attributes {
        match attribute {
            tl::enums::DocumentAttribute::Video(a) => parts.video = Some(a),
            tl::enums::DocumentAttribute::Audio(a) => parts.audio = Some(a),
            tl::enums::DocumentAttribute::Sticker(a) => parts.sticker = Some(a),
            tl::enums::DocumentAttribute::Filename(a) => parts.file_name = Some(&a.file_name),
            _ => {}
        }
    }
    parts
}

/// A document's `thumbs` the way Pyrogram's `Thumbnail._parse` builds them:
/// every plain size (no sorting or dropping — that is photo-only), each with
/// its own packed `file_id` in the thumbnail format (type THUMBNAIL, the size
/// letter riding inside).
fn document_thumbs_json(parts: &DocumentParts<'_>) -> Value {
    let Some(thumbs) = &parts.doc.thumbs else {
        return Value::Null;
    };
    let unique_id = pack_document_unique_id(parts.doc.id);
    let entries: Vec<Value> = thumbs
        .iter()
        .filter_map(|thumb| match thumb {
            tl::enums::PhotoSize::Size(s) => Some(versioned(json!({
                "file_id": pack_thumbnail_file_id(
                    FILE_TYPE_THUMBNAIL,
                    FILE_TYPE_THUMBNAIL,
                    parts.doc.id,
                    parts.doc.access_hash,
                    parts.doc.dc_id,
                    &parts.doc.file_reference,
                    &s.r#type,
                ),
                "file_unique_id": unique_id,
                "width": s.w,
                "height": s.h,
                "file_size": s.size,
            }))),
            _ => None,
        })
        .collect();
    if entries.is_empty() {
        Value::Null
    } else {
        Value::Array(entries)
    }
}

/// The shared document identity fields (Pyrogram's document-derived types
/// all start with these).
fn document_common_json(
    parts: &DocumentParts<'_>,
    file_type: i32,
) -> serde_json::Map<String, Value> {
    let mut value = versioned(json!({
        "file_id": pack_document_file_id(
            file_type,
            parts.doc.id,
            parts.doc.access_hash,
            parts.doc.dc_id,
            &parts.doc.file_reference,
        ),
        "file_unique_id": pack_document_unique_id(parts.doc.id),
        "file_name": parts.file_name,
        "mime_type": parts.doc.mime_type,
        "file_size": parts.doc.size,
        "date": parts.doc.date,
    }));
    let Value::Object(map) = &mut value else {
        unreachable!("built as an object");
    };
    std::mem::take(map)
}

/// A `messageMediaDocument` as its schema media tier — Pyrogram's exact
/// classification (`Message._parse`'s attribute dispatch, in its order):
/// an `Animated` attribute wins over everything (a GIF is an Animation even
/// with Video attributes riding along), then Sticker, then Video (round
/// video becomes a VideoNote), then Audio (voice notes are audio with
/// `voice=true`), and a plain Document otherwise. `None` when the media
/// carries no document object at all.
pub fn document_media_json(
    media: &tl::types::MessageMediaDocument,
) -> Option<(&'static str, Value)> {
    let tl::enums::Document::Document(doc) = media.document.as_ref()? else {
        return None;
    };
    let parts = document_parts(doc);

    let animated = doc
        .attributes
        .iter()
        .any(|a| matches!(a, tl::enums::DocumentAttribute::Animated));

    let (kind, value) = if animated {
        (MEDIA_KIND_ANIMATION, animation_json(&parts))
    } else if let Some(sticker) = parts.sticker {
        // Sticker dimensions: the ImageSize attribute, else the Video one
        // (video stickers), else Telegram's 512 px; animated/video by
        // Telegram's mime conventions.
        let (w, h) = doc
            .attributes
            .iter()
            .find_map(|a| match a {
                tl::enums::DocumentAttribute::ImageSize(s) => Some((s.w, s.h)),
                _ => None,
            })
            .or(parts.video.map(|v| (v.w, v.h)))
            .unwrap_or((512, 512));
        let mut map = document_common_json(&parts, FILE_TYPE_STICKER);
        map.insert("width".into(), json!(w));
        map.insert("height".into(), json!(h));
        map.insert(
            "is_animated".into(),
            json!(doc.mime_type == "application/x-tgsticker"),
        );
        map.insert("is_video".into(), json!(doc.mime_type == "video/webm"));
        map.insert(
            "emoji".into(),
            json!((!sticker.alt.is_empty()).then_some(&sticker.alt)),
        );
        map.insert("thumbs".into(), document_thumbs_json(&parts));
        (MEDIA_KIND_STICKER, Value::Object(map))
    } else if let Some(video) = parts.video {
        if video.round_message {
            // VideoNote: `length` is the square side.
            let mut map = document_common_json(&parts, FILE_TYPE_VIDEO_NOTE);
            map.insert("duration".into(), json!(video.duration as i64));
            map.insert("length".into(), json!(video.w));
            map.insert("thumbs".into(), document_thumbs_json(&parts));
            (MEDIA_KIND_VIDEO_NOTE, Value::Object(map))
        } else {
            let mut map = document_common_json(&parts, FILE_TYPE_VIDEO);
            map.insert("duration".into(), json!(video.duration as i64));
            map.insert("width".into(), json!(video.w));
            map.insert("height".into(), json!(video.h));
            map.insert("supports_streaming".into(), json!(video.supports_streaming));
            map.insert("ttl_seconds".into(), json!(media.ttl_seconds));
            map.insert("thumbs".into(), document_thumbs_json(&parts));
            (MEDIA_KIND_VIDEO, Value::Object(map))
        }
    } else if let Some(audio) = parts.audio {
        if audio.voice {
            // Voice: no filename attribute in Pyrogram's Voice type.
            let mut map = document_common_json(&parts, FILE_TYPE_VOICE);
            map.insert("duration".into(), json!(audio.duration));
            map.insert(
                "waveform".into(),
                json!(audio.waveform.as_ref().map(|w| b64_waveform(w))),
            );
            (MEDIA_KIND_VOICE, Value::Object(map))
        } else {
            let mut map = document_common_json(&parts, FILE_TYPE_AUDIO);
            map.insert("duration".into(), json!(audio.duration));
            map.insert("performer".into(), json!(audio.performer));
            map.insert("title".into(), json!(audio.title));
            map.insert("thumbs".into(), document_thumbs_json(&parts));
            (MEDIA_KIND_AUDIO, Value::Object(map))
        }
    } else {
        let mut map = document_common_json(&parts, FILE_TYPE_DOCUMENT);
        map.insert("thumbs".into(), document_thumbs_json(&parts));
        (MEDIA_KIND_DOCUMENT, Value::Object(map))
    };
    Some((kind, value))
}

/// An animated document as schema `animation`; its Video attribute, if any,
/// carries the duration and size.
fn animation_json(parts: &DocumentParts<'_>) -> Value {
    let (duration, w, h) = parts
        .video
        .map(|v| (v.duration, v.w, v.h))
        .unwrap_or((0.0, 0, 0));
    let mut map = document_common_json(parts, FILE_TYPE_ANIMATION);
    map.insert("duration".into(), json!(duration as i64));
    map.insert("width".into(), json!(w));
    map.insert("height".into(), json!(h));
    map.insert("thumbs".into(), document_thumbs_json(parts));
    Value::Object(map)
}

/// A voice waveform, URL-safe base64 without padding (the Python layer
/// decodes it back into Pyrogram's raw `bytes` attribute).
fn b64_waveform(waveform: &[u8]) -> String {
    b64_urlsafe_encode(waveform)
}

/// A link preview as schema `web_page`: Pyrogram's `WebPage` scalars.
fn web_page_json(page: &tl::types::WebPage) -> Value {
    versioned(json!({
        "id": page.id.to_string(),
        "url": page.url,
        "display_url": page.display_url,
        "type": page.r#type,
        "site_name": page.site_name,
        "title": page.title,
        "description": page.description,
        "embed_url": page.embed_url,
        "embed_type": page.embed_type,
        "embed_width": page.embed_width,
        "embed_height": page.embed_height,
        "duration": page.duration,
        "author": page.author,
    }))
}

/// Pyrogram's text/caption routing: a media message's body is its caption,
/// except for link previews, which leave the message a text. Empty bodies
/// are `None`.
fn text_and_caption(media: &Value, raw_text: &str) -> (Option<String>, Option<String>) {
    let body = (!raw_text.is_empty()).then(|| raw_text.to_string());
    match media {
        Value::Bool(false) | Value::Null => (body, None),
        Value::String(kind) if kind == MEDIA_KIND_WEB_PAGE => (body, None),
        _ => (None, body),
    }
}

/// The media fields of a schema `message` — the `media` kind flag, the
/// per-kind media object (`photo`, `video`, `audio`, …) and
/// `has_media_spoiler` — mirroring the fields Pyrogram's `Message._parse`
/// sets. The `media` value is the kind string for parsed tiers and `true`
/// for other media (Pyrogram's unknown-media flag).
pub fn media_object_fields(
    media: Option<&tl::enums::MessageMedia>,
) -> serde_json::Map<String, Value> {
    let mut fields = serde_json::Map::new();
    for kind in [
        MEDIA_KIND_PHOTO,
        MEDIA_KIND_VIDEO,
        MEDIA_KIND_AUDIO,
        MEDIA_KIND_VOICE,
        MEDIA_KIND_ANIMATION,
        MEDIA_KIND_DOCUMENT,
        MEDIA_KIND_STICKER,
        MEDIA_KIND_VIDEO_NOTE,
        MEDIA_KIND_POLL,
        MEDIA_KIND_LOCATION,
        MEDIA_KIND_VENUE,
        MEDIA_KIND_CONTACT,
        MEDIA_KIND_DICE,
        MEDIA_KIND_GAME,
        MEDIA_KIND_WEB_PAGE,
    ] {
        fields.insert(kind.into(), Value::Null);
    }

    let (media_kind, media_value, spoiler): (Value, Value, bool) = match media {
        // No media at all — `messageMediaEmpty` included, like Pyrogram
        // (the text stays a text).
        None | Some(tl::enums::MessageMedia::Empty) => (json!(false), Value::Null, false),
        Some(tl::enums::MessageMedia::Photo(p)) => (
            json!(MEDIA_KIND_PHOTO),
            p.photo
                .as_ref()
                .and_then(|_| photo_media_json(p))
                .unwrap_or(Value::Null),
            p.spoiler,
        ),
        Some(tl::enums::MessageMedia::Poll(p)) => {
            (json!(MEDIA_KIND_POLL), poll_media_json(p), false)
        }
        Some(tl::enums::MessageMedia::Geo(g)) => (
            json!(MEDIA_KIND_LOCATION),
            location_media_json(&g.geo),
            false,
        ),
        Some(tl::enums::MessageMedia::Venue(v)) => {
            (json!(MEDIA_KIND_VENUE), venue_media_json(v), false)
        }
        Some(tl::enums::MessageMedia::Contact(c)) => {
            (json!(MEDIA_KIND_CONTACT), contact_media_json(c), false)
        }
        Some(tl::enums::MessageMedia::Dice(d)) => {
            (json!(MEDIA_KIND_DICE), dice_media_json(d), false)
        }
        Some(tl::enums::MessageMedia::Game(g)) => {
            (json!(MEDIA_KIND_GAME), game_media_json(g), false)
        }
        Some(tl::enums::MessageMedia::Document(d)) => match document_media_json(d) {
            Some((kind, value)) => (json!(kind), value, d.spoiler),
            // The document object itself is empty — the message is still
            // document media, Pyrogram just has no typed object for it.
            None => (json!(true), Value::Null, d.spoiler),
        },
        // A link preview is media that keeps the message a text, like
        // Pyrogram; a still-pending preview is no media at all.
        Some(tl::enums::MessageMedia::WebPage(w)) => match &w.webpage {
            tl::enums::WebPage::Page(page) => {
                (json!(MEDIA_KIND_WEB_PAGE), web_page_json(page), false)
            }
            _ => (json!(false), Value::Null, false),
        },
        // Media Pyrogram has no type for: its `media` is `None` and the
        // message stays a text.
        Some(_) => (json!(false), Value::Null, false),
    };

    fields.insert("media".into(), media_kind.clone());
    if let (Value::String(kind), Value::Object(_)) = (&media_kind, &media_value) {
        fields.insert(kind.as_str().to_string(), media_value);
    }
    fields.insert("has_media_spoiler".into(), json!(spoiler));
    fields
}

/// A message's reply markup as schema `reply_markup`, tagged by `type`:
/// `inline` (`inline_keyboard` rows), `reply` (`keyboard` rows and its
/// flags), `remove` or `force_reply`; the field names are Pyrogram's.
fn reply_markup_json(markup: Option<&tl::enums::ReplyMarkup>) -> Value {
    let Some(markup) = markup else {
        return Value::Null;
    };
    let rows = |rows: &[tl::enums::KeyboardButtonRow]| -> Vec<Vec<Value>> {
        rows.iter()
            .map(|tl::enums::KeyboardButtonRow::Row(row)| {
                row.buttons.iter().map(keyboard_button_json).collect()
            })
            .collect()
    };
    versioned(match markup {
        tl::enums::ReplyMarkup::ReplyInlineMarkup(m) => json!({
            "type": "inline",
            "inline_keyboard": rows(&m.rows),
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardMarkup(m) => json!({
            "type": "reply",
            "keyboard": rows(&m.rows),
            "is_persistent": m.persistent,
            "resize_keyboard": m.resize,
            "one_time_keyboard": m.single_use,
            "selective": m.selective,
            "placeholder": m.placeholder,
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardHide(m) => json!({
            "type": "remove",
            "selective": m.selective,
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardForceReply(m) => json!({
            "type": "force_reply",
            "selective": m.selective,
            "placeholder": m.placeholder,
        }),
    })
}

/// One keyboard button: its text plus the field that says what it does,
/// named like Pyrogram's `InlineKeyboardButton` / `KeyboardButton`.
/// Callback data that is not UTF-8 travels as `callback_data_b64`.
fn keyboard_button_json(button: &tl::enums::KeyboardButton) -> Value {
    use tl::enums::KeyboardButton as B;
    match button {
        B::Callback(b) => match std::str::from_utf8(&b.data) {
            Ok(data) => json!({"text": b.text, "callback_data": data}),
            Err(_) => json!({
                "text": b.text,
                "callback_data_b64": b64_urlsafe_encode(&b.data),
            }),
        },
        B::Url(b) => json!({"text": b.text, "url": b.url}),
        B::UrlAuth(b) => json!({"text": b.text, "url": b.url}),
        B::UserProfile(b) => json!({"text": b.text, "user_id": b.user_id}),
        B::SwitchInline(b) if b.same_peer => {
            json!({"text": b.text, "switch_inline_query_current_chat": b.query})
        }
        B::SwitchInline(b) => json!({"text": b.text, "switch_inline_query": b.query}),
        B::Game(b) => json!({"text": b.text, "callback_game": true}),
        B::WebView(b) => json!({"text": b.text, "web_app_url": b.url}),
        B::SimpleWebView(b) => json!({"text": b.text, "web_app_url": b.url}),
        B::RequestPhone(b) => json!({"text": b.text, "request_contact": true}),
        B::RequestGeoLocation(b) => json!({"text": b.text, "request_location": true}),
        // Plain buttons, and kinds Pyrogram has no field for: the text alone.
        other => json!({"text": keyboard_button_text(other)}),
    }
}

fn keyboard_button_text(button: &tl::enums::KeyboardButton) -> &str {
    use tl::enums::KeyboardButton as B;
    match button {
        B::Button(b) => &b.text,
        B::Callback(b) => &b.text,
        B::Url(b) => &b.text,
        B::RequestPhone(b) => &b.text,
        B::RequestGeoLocation(b) => &b.text,
        B::SwitchInline(b) => &b.text,
        B::Game(b) => &b.text,
        B::Buy(b) => &b.text,
        B::UrlAuth(b) => &b.text,
        B::InputKeyboardButtonUrlAuth(b) => &b.text,
        B::RequestPoll(b) => &b.text,
        B::InputKeyboardButtonUserProfile(b) => &b.text,
        B::UserProfile(b) => &b.text,
        B::WebView(b) => &b.text,
        B::SimpleWebView(b) => &b.text,
        B::RequestPeer(b) => &b.text,
        B::InputKeyboardButtonRequestPeer(b) => &b.text,
        B::Copy(b) => &b.text,
    }
}

/// A raw TL entity list as schema `entities` (Pyrogram's
/// `MessageEntityType` values), or `None` when the message has none.
pub fn entities_value(entities: Option<&[tl::enums::MessageEntity]>) -> Value {
    let Some(entities) = entities else {
        return Value::Null;
    };
    let list: Vec<Value> = entities
        .iter()
        .filter_map(|entity| {
            let (ty, offset, length) = match entity {
                tl::enums::MessageEntity::Mention(e) => ("mention", e.offset, e.length),
                tl::enums::MessageEntity::Hashtag(e) => ("hashtag", e.offset, e.length),
                tl::enums::MessageEntity::Cashtag(e) => ("cashtag", e.offset, e.length),
                tl::enums::MessageEntity::BotCommand(e) => ("bot_command", e.offset, e.length),
                tl::enums::MessageEntity::Url(e) => ("url", e.offset, e.length),
                tl::enums::MessageEntity::Email(e) => ("email", e.offset, e.length),
                tl::enums::MessageEntity::Phone(e) => ("phone_number", e.offset, e.length),
                tl::enums::MessageEntity::Bold(e) => ("bold", e.offset, e.length),
                tl::enums::MessageEntity::Italic(e) => ("italic", e.offset, e.length),
                tl::enums::MessageEntity::Underline(e) => ("underline", e.offset, e.length),
                tl::enums::MessageEntity::Strike(e) => ("strikethrough", e.offset, e.length),
                tl::enums::MessageEntity::Spoiler(e) => ("spoiler", e.offset, e.length),
                tl::enums::MessageEntity::Code(e) => ("code", e.offset, e.length),
                tl::enums::MessageEntity::Pre(e) => ("pre", e.offset, e.length),
                tl::enums::MessageEntity::TextUrl(e) => ("text_link", e.offset, e.length),
                tl::enums::MessageEntity::MentionName(e) => ("text_mention", e.offset, e.length),
                tl::enums::MessageEntity::Blockquote(e) => ("blockquote", e.offset, e.length),
                tl::enums::MessageEntity::CustomEmoji(e) => ("custom_emoji", e.offset, e.length),
                tl::enums::MessageEntity::BankCard(e) => ("bank_card", e.offset, e.length),
                tl::enums::MessageEntity::Unknown(e) => ("unknown", e.offset, e.length),
                // Input-only and newer kinds Pyrogram has no type for.
                _ => return None,
            };
            let mut value = json!({"type": ty, "offset": offset, "length": length});
            match entity {
                tl::enums::MessageEntity::TextUrl(e) => {
                    value["url"] = json!(e.url);
                }
                tl::enums::MessageEntity::Pre(e) => {
                    value["language"] = json!(e.language);
                }
                tl::enums::MessageEntity::MentionName(e) => {
                    value["user_id"] = json!(e.user_id);
                }
                tl::enums::MessageEntity::CustomEmoji(e) => {
                    value["custom_emoji_id"] = json!(e.document_id);
                }
                _ => {}
            }
            Some(value)
        })
        .collect();
    if list.is_empty() {
        Value::Null
    } else {
        Value::Array(list)
    }
}
/// A raw TL photo as the schema `Photo` Pyrogram's `Photo._parse` builds: the
/// packed `file_id` / `file_unique_id` (the Bot API / TDLib wire format, see
/// `file_id.rs`), the largest size's dimensions, and every thumbnail with
/// its own re-usable `file_id`. `None` when no size carries dimensions —
/// Pyrogram has no `Photo` for that either. Shared by the message-photo
/// tier and the game tier (a game's photo is the same raw photo shape).
pub fn photo_json_from_photo(photo: &tl::types::Photo, ttl_seconds: Option<i32>) -> Option<Value> {
    let size_char = |r#type: &str| r#type.chars().next().unwrap_or('x');

    // Pyrogram's `main` size: the real sizes (progressive ones count at
    // their biggest part), sorted by size; the largest wins. Stripped and
    // path sizes carry no dimensions and never qualify.
    let mut candidates: Vec<(char, i32, i32, i32)> = Vec::new();
    // Pyrogram's thumbnails (`Thumbnail._parse`): plain sizes only.
    let mut plain_sizes: Vec<(char, i32, i32, i32)> = Vec::new();
    for size in &photo.sizes {
        match size {
            tl::enums::PhotoSize::Size(s) => {
                let entry = (size_char(&s.r#type), s.w, s.h, s.size);
                candidates.push(entry);
                plain_sizes.push(entry);
            }
            tl::enums::PhotoSize::Progressive(s) => candidates.push((
                size_char(&s.r#type),
                s.w,
                s.h,
                s.sizes.iter().copied().max().unwrap_or(0),
            )),
            _ => {}
        }
    }
    candidates.sort_by_key(|&(_, _, _, size)| size);
    plain_sizes.sort_by_key(|&(_, _, _, size)| size);
    let main = candidates.last().copied()?;

    let unique_id = pack_document_unique_id(photo.id);
    let pack = |size_type: char| {
        pack_photo_file_id(
            photo.id,
            photo.access_hash,
            photo.dc_id,
            &photo.file_reference,
            &size_type.to_string(),
        )
    };

    // Pyrogram's `Photo.thumbs`: every plain size but the largest, each with
    // its own packed file_id (the size rides inside it). A photo with only
    // progressive sizes has none.
    let thumbs: Vec<Value> = plain_sizes
        .split_last()
        .map_or(&[][..], |(_, rest)| rest)
        .iter()
        .map(|&(r#type, w, h, size)| {
            versioned(json!({
                "file_id": pack(r#type),
                "file_unique_id": unique_id,
                "width": w,
                "height": h,
                "file_size": size,
            }))
        })
        .collect();

    Some(versioned(json!({
        "file_id": pack(main.0),
        "file_unique_id": unique_id,
        "width": main.1,
        "height": main.2,
        "file_size": main.3,
        "date": photo.date,
        "ttl_seconds": ttl_seconds,
        "has_stickers": photo.has_stickers,
        "thumbs": (!thumbs.is_empty()).then_some(thumbs),
    })))
}

/// A `messageMediaPhoto` as schema `photo` — the shared photo builder over
/// the message media's photo (the ttl rides the media, not the photo).
/// `None` when the photo object itself is empty — the message is still photo
/// media, Pyrogram just has no `Photo` for it either.
pub fn photo_media_json(media: &tl::types::MessageMediaPhoto) -> Option<Value> {
    let tl::enums::Photo::Photo(photo) = media.photo.as_ref()? else {
        return None;
    };
    photo_json_from_photo(photo, media.ttl_seconds)
}

/// A `messageMediaGeo` as schema `location` — Pyrogram's `Location._parse`
/// fields: the plain coordinates, or `None` when the geo point is empty
/// (the message is still location media, Pyrogram's parse returns `None`
/// there too).
pub fn location_media_json(geo: &tl::enums::GeoPoint) -> Value {
    match geo {
        tl::enums::GeoPoint::Point(point) => versioned(json!({
            "longitude": point.long,
            "latitude": point.lat,
        })),
        tl::enums::GeoPoint::Empty => Value::Null,
    }
}

/// A `messageMediaVenue` as schema `venue` — exactly the fields Pyrogram's
/// `Venue._parse` sets: the nested `Location` (empty when the point is),
/// and the foursquare identifiers the way Pyrogram collapses them (an
/// empty `venue_id` becomes `None`; `venue_type` rides verbatim).
pub fn venue_media_json(media: &tl::types::MessageMediaVenue) -> Value {
    versioned(json!({
        "location": location_media_json(&media.geo),
        "title": media.title,
        "address": media.address,
        "foursquare_id": (!media.venue_id.is_empty()).then(|| media.venue_id.clone()),
        "foursquare_type": media.venue_type,
    }))
}

/// A `messageMediaContact` as schema `contact` — exactly the fields
/// Pyrogram's `Contact._parse` sets (the empty string and the zero user id
/// both collapse to `None`).
pub fn contact_media_json(media: &tl::types::MessageMediaContact) -> Value {
    versioned(json!({
        "phone_number": media.phone_number,
        "first_name": media.first_name,
        "last_name": (!media.last_name.is_empty()).then(|| media.last_name.clone()),
        "user_id": (media.user_id != 0).then_some(media.user_id),
        "vcard": (!media.vcard.is_empty()).then(|| media.vcard.clone()),
    }))
}

/// A `messageMediaDice` as schema `dice` — the emoticon and its rolled
/// value, Pyrogram's `Dice._parse` fields.
pub fn dice_media_json(media: &tl::types::MessageMediaDice) -> Value {
    versioned(json!({
        "emoji": media.emoticon,
        "value": media.value,
    }))
}

/// A `messageMediaGame` as schema `game` — exactly the fields Pyrogram's
/// `Game._parse` sets: the game's identity and texts, its cover photo as
/// the same `Photo` the message-photo tier builds, and its animation
/// document as an `Animation` when the game carries one.
pub fn game_media_json(media: &tl::types::MessageMediaGame) -> Value {
    let tl::enums::Game::Game(game) = &media.game;
    let photo = match &game.photo {
        tl::enums::Photo::Photo(photo) => photo_json_from_photo(photo, None),
        tl::enums::Photo::Empty(_) => None,
    };
    let animation = match &game.document {
        Some(tl::enums::Document::Document(doc)) => Some(animation_json(&document_parts(doc))),
        _ => None,
    };
    versioned(json!({
        "id": game.id,
        "title": game.title,
        "short_name": game.short_name,
        "description": game.description,
        "photo": photo,
        "animation": animation,
    }))
}

/// A `messageMediaPoll` as schema `poll` — exactly the fields Pyrogram's
/// `Poll._parse` sets. The layer-227 shapes are flattened to Pyrogram's:
/// the question and the answer texts are `TextWithEntities` here but plain
/// strings in Pyrogram (whose `Poll` type has no entity fields for them),
/// and the vote state rides in the media's `PollResults`.
pub fn poll_media_json(media: &tl::types::MessageMediaPoll) -> Value {
    let tl::enums::Poll::Poll(poll) = &media.poll;
    let question = match &poll.question {
        tl::enums::TextWithEntities::Entities(text) => text.text.clone(),
    };
    let tl::enums::PollResults::Results(results) = &media.results;

    // The per-option vote state, aligned by index exactly like Pyrogram's
    // `results[i]`; options without a reported result count zero votes.
    let empty = Vec::new();
    let option_results = results.results.as_deref().unwrap_or(&empty);

    let mut options = Vec::with_capacity(poll.answers.len());
    let mut chosen_option_id = Value::Null;
    let mut correct_option_id = Value::Null;
    for (i, raw_answer) in poll.answers.iter().enumerate() {
        // A received poll only carries concrete answers — `InputPollAnswer`
        // is a send-side shape and never rides inside `messageMediaPoll`.
        let tl::enums::PollAnswer::Answer(answer) = raw_answer else {
            continue;
        };
        let text = match &answer.text {
            tl::enums::TextWithEntities::Entities(text) => text.text.clone(),
        };
        let mut voter_count = 0;
        if let Some(result) = option_results.get(i) {
            let tl::enums::PollAnswerVoters::Voters(result) = result;
            voter_count = result.voters.unwrap_or(0);
            if result.chosen {
                chosen_option_id = json!(i);
            }
            if result.correct {
                correct_option_id = json!(i);
            }
        }
        options.push(json!({
            "text": text,
            "voter_count": voter_count,
            "data": b64_urlsafe_encode(&answer.option),
        }));
    }

    versioned(json!({
        // Pyrogram strings the id — the Bot API's shape.
        "id": poll.id.to_string(),
        "question": question,
        "options": options,
        "total_voter_count": results.total_voters.unwrap_or(0),
        "is_closed": poll.closed,
        "is_anonymous": !poll.public_voters,
        "type": if poll.quiz { POLL_TYPE_QUIZ } else { POLL_TYPE_REGULAR },
        "allows_multiple_answers": poll.multiple_choice,
        "chosen_option_id": chosen_option_id,
        "correct_option_id": correct_option_id,
        "explanation": results.solution,
        "explanation_entities": entities_value(results.solution_entities.as_deref()),
        "open_period": poll.close_period,
        "close_date": poll.close_date,
    }))
}

/// A grammers `Message` as schema `message`: the raw builder, with the chat
/// and sender taken from grammers' peer map (which the raw message lacks).
pub fn message_json(message: &Message) -> Value {
    let mut value = raw_message_json(&message.raw, &[], &[]);
    let (from_user, sender_chat) = match message.sender() {
        Some(Peer::User(user)) => (user_json(user), Value::Null),
        // Channel/group senders (anonymous admins, channel posts) map to `sender_chat`.
        Some(peer @ (Peer::Group(_) | Peer::Channel(_))) => (Value::Null, peer_json(peer)),
        None => (Value::Null, Value::Null),
    };
    if let Some(chat) = message.peer() {
        value["chat"] = peer_json(chat);
    }
    value["from_user"] = from_user;
    value["sender_chat"] = sender_chat;
    value
}

/// An `Update` as an envelope: `new_message` / `edited_message` / `callback_query`
/// / `inline_query` / `raw`.
pub fn update_json(update: &Update) -> Value {
    match update {
        Update::NewMessage(message) => {
            versioned(json!({"type": "new_message", "message": message_json(message)}))
        }
        Update::MessageEdited(message) => {
            versioned(json!({"type": "edited_message", "message": message_json(message)}))
        }
        Update::CallbackQuery(query) => versioned(json!({
            "type": "callback_query",
            "callback_query": callback_query_json(query),
        })),
        Update::InlineQuery(query) => versioned(json!({
            "type": "inline_query",
            "inline_query": inline_query_json(query),
        })),
        Update::MessageDeleted(_) => versioned(json!({"type": "raw", "name": "message_deleted"})),
        Update::InlineSend(_) => versioned(json!({"type": "raw", "name": "inline_send"})),
        Update::Raw(_) => versioned(json!({"type": "raw", "name": "raw"})),
        _ => versioned(json!({"type": "raw", "name": "raw"})),
    }
}

/// A `CallbackQuery` update as schema `callback_query`.
pub fn callback_query_json(query: &CallbackQuery) -> Value {
    let from_user = match query.sender() {
        Some(Peer::User(user)) => Some(user_json(user)),
        _ => None,
    };
    let chat = query.peer().map(peer_json);

    let (id, chat_instance, message_id, inline_message_id, game_short_name, data) = match &query.raw
    {
        tl::enums::Update::BotCallbackQuery(u) => (
            u.query_id,
            u.chat_instance,
            Some(u.msg_id),
            None,
            &u.game_short_name,
            u.data.as_deref(),
        ),
        tl::enums::Update::InlineBotCallbackQuery(u) => (
            u.query_id,
            u.chat_instance,
            None,
            Some(pack_inline_message_id(&u.msg_id)),
            &u.game_short_name,
            u.data.as_deref(),
        ),
        // grammers builds callback queries from the two updates above only
        _ => return Value::Null,
    };

    let mut value = json!({
        "id": id.to_string(),
        "from_user": from_user,
        "chat": chat,
        "chat_instance": chat_instance.to_string(),
        "message_id": message_id,
        "inline_message_id": inline_message_id,
        "game_short_name": game_short_name,
        "data": Value::Null,
    });
    // Pyrogram decodes the data when it is UTF-8 and keeps the bytes
    // otherwise; bytes travel as URL-safe base64.
    if let Some(data) = data {
        match std::str::from_utf8(data) {
            Ok(text) => value["data"] = json!(text),
            Err(_) => value["data_b64"] = json!(b64_urlsafe_encode(data)),
        }
    }
    versioned(value)
}

/// The Bot API's string form of an inline message id: its fields packed
/// little-endian, URL-safe base64 without padding.
fn pack_inline_message_id(id: &tl::enums::InputBotInlineMessageId) -> String {
    let mut packed = Vec::with_capacity(28);
    match id {
        tl::enums::InputBotInlineMessageId::Id(id) => {
            packed.extend_from_slice(&id.dc_id.to_le_bytes());
            packed.extend_from_slice(&id.id.to_le_bytes());
            packed.extend_from_slice(&id.access_hash.to_le_bytes());
        }
        tl::enums::InputBotInlineMessageId::Id64(id) => {
            packed.extend_from_slice(&id.dc_id.to_le_bytes());
            packed.extend_from_slice(&id.owner_id.to_le_bytes());
            packed.extend_from_slice(&id.id.to_le_bytes());
            packed.extend_from_slice(&id.access_hash.to_le_bytes());
        }
    }
    b64_urlsafe_encode(&packed)
}

/// An `InlineQuery` update as schema `inline_query`.
pub fn inline_query_json(query: &InlineQuery) -> Value {
    let from_user = query.sender().map(user_json);

    versioned(json!({
        "id": query.query_id().to_string(),
        "from_user": from_user,
        "query": query.text(),
        "offset": query.offset(),
    }))
}

/// A raw TL user as schema `user` (used when only the raw object is at hand,
/// e.g. inside participant listings).
pub fn raw_user_json(user: &tl::enums::User) -> Value {
    match user {
        tl::enums::User::User(u) => {
            // Same avatar → dc_id contract as `user_json`.
            let dc_id = u.photo.as_ref().and_then(|photo| match photo {
                tl::enums::UserProfilePhoto::Photo(photo) => Some(photo.dc_id),
                tl::enums::UserProfilePhoto::Empty => None,
            });
            versioned(json!({
                "id": u.id,
                "is_bot": u.bot,
                "is_deleted": u.deleted,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "username": u.username,
                "language_code": u.lang_code,
                "is_verified": u.verified,
                "dc_id": dc_id,
            }))
        }
        tl::enums::User::Empty(empty) => versioned(json!({
            "id": empty.id,
            "is_bot": false,
            "is_deleted": true,
            "first_name": None::<String>,
            "last_name": None::<String>,
            "username": None::<String>,
            "language_code": None::<String>,
            "is_verified": false,
            "dc_id": None::<i32>,
        })),
    }
}

/// Admin rights as schema `privileges` (pyrogram `ChatPrivileges`).
pub fn admin_rights_json(rights: &tl::enums::ChatAdminRights) -> Value {
    let tl::enums::ChatAdminRights::Rights(rights) = rights;
    json!({
        "can_manage_chat": rights.other,
        "can_change_info": rights.change_info,
        "can_post_messages": rights.post_messages,
        "can_edit_messages": rights.edit_messages,
        "can_delete_messages": rights.delete_messages,
        "can_restrict_members": rights.ban_users,
        "can_invite_users": rights.invite_users,
        "can_pin_messages": rights.pin_messages,
        "can_promote_members": rights.add_admins,
        "is_anonymous": rights.anonymous,
        "can_manage_video_chats": rights.manage_call,
    })
}

/// Banned rights as schema `banned_rights`, in Pyrogram's `ChatPermissions`
/// sense: the wire's flags say what is denied, `true` here means allowed.
pub fn banned_rights_json(rights: &tl::enums::ChatBannedRights) -> Value {
    let tl::enums::ChatBannedRights::Rights(rights) = rights;
    json!({
        "until_date": rights.until_date,
        "can_send_messages": !rights.send_messages,
        "can_send_media_messages": !rights.send_media,
        // Allowed when any of the four kinds is (Pyrogram's `any`).
        "can_send_other_messages": !(rights.send_stickers
            && rights.send_gifs
            && rights.send_games
            && rights.send_inline),
        "can_send_polls": !rights.send_polls,
        "can_add_web_page_previews": !rights.embed_links,
        "can_change_info": !rights.change_info,
        "can_invite_users": !rights.invite_users,
        "can_pin_messages": !rights.pin_messages,
    })
}

fn user_by_id(users: &[tl::enums::User], user_id: i64) -> Value {
    find_user(users, user_id)
        .map(raw_user_json)
        .unwrap_or(Value::Null)
}

fn find_user(users: &[tl::enums::User], user_id: i64) -> Option<&tl::enums::User> {
    users.iter().find(|u| u.id() == user_id)
}

fn find_chat(chats: &[tl::enums::Chat], chat_id: i64) -> Option<&tl::enums::Chat> {
    chats.iter().find(|c| c.id() == chat_id)
}

fn marked_user_id(id: i64) -> i64 {
    PeerId::user_unchecked(id).bot_api_dialog_id_unchecked()
}

fn marked_chat_id(id: i64) -> i64 {
    PeerId::chat_unchecked(id).bot_api_dialog_id_unchecked()
}

fn marked_channel_id(id: i64) -> i64 {
    PeerId::channel_unchecked(id).bot_api_dialog_id_unchecked()
}

/// A `chat` schema dict with null metadata (fallback when the envelope does
/// not carry the peer's full object).
pub fn chat_json_stub(id: i64, chat_type: &str) -> Value {
    versioned(json!({
        "id": id,
        "type": chat_type,
        "title": None::<String>,
        "username": None::<String>,
        "first_name": None::<String>,
        "last_name": None::<String>,
    }))
}

/// A raw TL user as schema `chat` — the user's side of a private
/// conversation (same shape as `peer_json`'s `Peer::User` arm).
pub fn raw_user_chat_json(user: &tl::enums::User) -> Value {
    let (id, is_bot, username, first_name, last_name) = match user {
        tl::enums::User::User(u) => (
            marked_user_id(u.id),
            u.bot,
            u.username.clone(),
            u.first_name.clone(),
            u.last_name.clone(),
        ),
        tl::enums::User::Empty(u) => (marked_user_id(u.id), false, None, None, None),
    };
    versioned(json!({
        "id": id,
        "type": if is_bot { "bot" } else { "private" },
        "title": None::<String>,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
    }))
}

/// A raw TL chat (basic group, channel, supergroup) as schema `chat` (same
/// shape as `peer_json`'s group/channel arms).
pub fn raw_chat_json(chat: &tl::enums::Chat) -> Value {
    let (id, chat_type, title, username): (i64, &str, Option<String>, Option<String>) = match chat {
        tl::enums::Chat::Chat(c) => (marked_chat_id(c.id), "group", Some(c.title.clone()), None),
        tl::enums::Chat::Forbidden(c) => {
            (marked_chat_id(c.id), "group", Some(c.title.clone()), None)
        }
        tl::enums::Chat::Empty(c) => (marked_chat_id(c.id), "group", None, None),
        tl::enums::Chat::Channel(c) => (
            marked_channel_id(c.id),
            if c.megagroup { "supergroup" } else { "channel" },
            Some(c.title.clone()),
            c.username.clone(),
        ),
        tl::enums::Chat::ChannelForbidden(c) => (
            marked_channel_id(c.id),
            if c.megagroup { "supergroup" } else { "channel" },
            Some(c.title.clone()),
            None,
        ),
    };
    versioned(json!({
        "id": id,
        "type": chat_type,
        "title": title,
        "username": username,
        "first_name": None::<String>,
        "last_name": None::<String>,
    }))
}

/// The conversation a raw message belongs to, looked up in the envelope's
/// user/chat lists (marked id + type; a stub when the peer is missing).
fn raw_peer_chat_json(
    peer: &tl::enums::Peer,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match peer {
        tl::enums::Peer::User(p) => find_user(users, p.user_id)
            .map(raw_user_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_user_id(p.user_id), "private")),
        tl::enums::Peer::Chat(p) => find_chat(chats, p.chat_id)
            .map(raw_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_chat_id(p.chat_id), "group")),
        tl::enums::Peer::Channel(p) => find_chat(chats, p.channel_id)
            .map(raw_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_channel_id(p.channel_id), "channel")),
    }
}

/// A raw message sender as the (`from_user`, `sender_chat`) pair — same
/// routing rule as `message_json`: user senders go to `from_user`, group and
/// channel senders (anonymous admins, channel posts) go to `sender_chat`.
fn raw_sender_json(
    from_id: Option<&tl::enums::Peer>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> (Value, Value) {
    match from_id {
        Some(tl::enums::Peer::User(p)) => (
            find_user(users, p.user_id)
                .map(raw_user_json)
                .unwrap_or(Value::Null),
            Value::Null,
        ),
        Some(tl::enums::Peer::Chat(p)) => (
            Value::Null,
            find_chat(chats, p.chat_id)
                .map(raw_chat_json)
                .unwrap_or_else(|| chat_json_stub(marked_chat_id(p.chat_id), "group")),
        ),
        Some(tl::enums::Peer::Channel(p)) => (
            Value::Null,
            find_chat(chats, p.channel_id)
                .map(raw_chat_json)
                .unwrap_or_else(|| chat_json_stub(marked_channel_id(p.channel_id), "channel")),
        ),
        None => (Value::Null, Value::Null),
    }
}

/// The message / user / chat lists of a `messages.getMessages` /
/// `channels.getMessages` reply — the `messages.Messages` envelope the
/// `get_messages` id lookups answer with. Pure form, unit-testable.
pub fn messages_envelope_parts(
    res: &tl::enums::messages::Messages,
) -> (
    Vec<tl::enums::Message>,
    Vec<tl::enums::User>,
    Vec<tl::enums::Chat>,
) {
    match res {
        tl::enums::messages::Messages::Messages(m) => {
            (m.messages.clone(), m.users.clone(), m.chats.clone())
        }
        tl::enums::messages::Messages::Slice(m) => {
            (m.messages.clone(), m.users.clone(), m.chats.clone())
        }
        tl::enums::messages::Messages::ChannelMessages(m) => {
            (m.messages.clone(), m.users.clone(), m.chats.clone())
        }
        // Only hash-addressed requests can answer "not modified" — id
        // lookups never do; treat it as no messages.
        tl::enums::messages::Messages::NotModified(_) => (Vec::new(), Vec::new(), Vec::new()),
    }
}

/// A raw TL message as schema `message`, its peers looked up in the
/// envelope's user/chat lists. Every message dict the core emits is built
/// here.
pub fn raw_message_json(
    message: &tl::enums::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let (mut map, raw_text, media, entities, markup) = match message {
        tl::enums::Message::Message(m) => {
            let mut map = common_message_fields(
                m.id,
                m.date,
                m.out,
                m.from_id.as_ref(),
                &m.peer_id,
                m.reply_to.as_ref(),
                users,
                chats,
            );
            map.extend(message_extra_fields(m, users, chats));
            (
                map,
                m.message.as_str(),
                m.media.as_ref(),
                m.entities.as_deref(),
                m.reply_markup.as_ref(),
            )
        }
        tl::enums::Message::Service(m) => {
            let mut map = common_message_fields(
                m.id,
                m.date,
                m.out,
                m.from_id.as_ref(),
                &m.peer_id,
                m.reply_to.as_ref(),
                users,
                chats,
            );
            map.insert("mentioned".into(), json!(m.mentioned));
            map.extend(service_action_fields(m, users));
            (map, "", None, None, None)
        }
        // Pyrogram's `Message.empty`: the id is valid but the message is gone
        // (deleted); everything else is unknown.
        tl::enums::Message::Empty(m) => {
            let value = json!({
                "id": m.id,
                "empty": true,
                "date": Value::Null,
                "outgoing": false,
                "chat": Value::Null,
                "from_user": Value::Null,
                "sender_chat": Value::Null,
                "reply_to_message_id": Value::Null,
            });
            let Value::Object(map) = value else {
                unreachable!("built as an object")
            };
            (map, "", None, None, None)
        }
    };

    let media_fields = media_object_fields(media);
    // Service messages carry neither text nor caption.
    let (text, caption) = if matches!(message, tl::enums::Message::Service(_)) {
        (None, None)
    } else {
        text_and_caption(&media_fields["media"], raw_text)
    };
    map.entry("service").or_insert(Value::Null);
    map.insert("text".into(), json!(text));
    map.insert("caption".into(), json!(caption));
    map.insert("entities".into(), entities_value(entities));
    map.insert("reply_markup".into(), reply_markup_json(markup));
    map.extend(media_fields);
    versioned(Value::Object(map))
}

/// A user the envelope's list carries, or one known by its id alone (live
/// updates do not expose their envelope's users).
fn user_or_stub(users: &[tl::enums::User], user_id: i64) -> Value {
    find_user(users, user_id)
        .map(raw_user_json)
        .unwrap_or_else(|| versioned(json!({"id": user_id})))
}

/// What a regular message carries besides its body: Pyrogram's forward,
/// via-bot, grouping, edit, view and signature fields.
fn message_extra_fields(
    m: &tl::types::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> serde_json::Map<String, Value> {
    let mut map = serde_json::Map::new();
    let mut set = |key: &str, value: Value| {
        map.insert(key.into(), value);
    };
    set("mentioned", json!(m.mentioned));
    set("from_scheduled", json!(m.from_scheduled));
    set("has_protected_content", json!(m.noforwards));
    set(
        "media_group_id",
        json!(m.grouped_id.map(|id| id.to_string())),
    );
    set("author_signature", json!(m.post_author));
    set("edit_date", json!(m.edit_date));
    set("views", json!(m.views));
    set("forwards", json!(m.forwards));
    set(
        "via_bot",
        m.via_bot_id
            .map_or(Value::Null, |id| user_or_stub(users, id)),
    );

    let (mut from, mut from_chat, mut sender_name) = (Value::Null, Value::Null, Value::Null);
    let (mut date, mut message_id, mut signature) = (Value::Null, Value::Null, Value::Null);
    if let Some(tl::enums::MessageFwdHeader::Header(fwd)) = &m.fwd_from {
        date = json!(fwd.date);
        sender_name = json!(fwd.from_name);
        match &fwd.from_id {
            Some(tl::enums::Peer::User(p)) => from = user_or_stub(users, p.user_id),
            Some(peer) => {
                from_chat = raw_peer_chat_json(peer, users, chats);
                message_id = json!(fwd.channel_post);
                signature = json!(fwd.post_author);
            }
            None => {}
        }
    }
    set("forward_from", from);
    set("forward_sender_name", sender_name);
    set("forward_from_chat", from_chat);
    set("forward_from_message_id", message_id);
    set("forward_signature", signature);
    set("forward_date", date);
    map
}

/// A service message's action as Pyrogram's `service` kind plus the field
/// that kind fills; actions Pyrogram has no kind for leave `service` null.
fn service_action_fields(
    m: &tl::types::MessageService,
    users: &[tl::enums::User],
) -> serde_json::Map<String, Value> {
    use tl::enums::MessageAction as A;
    let sender_id = match &m.from_id {
        Some(tl::enums::Peer::User(p)) => Some(p.user_id),
        _ => None,
    };
    let (kind, key, value) = match &m.action {
        A::ChatAddUser(a) => (
            "new_chat_members",
            "new_chat_members",
            json!(a
                .users
                .iter()
                .map(|&id| user_or_stub(users, id))
                .collect::<Vec<_>>()),
        ),
        A::ChatJoinedByLink(_) | A::ChatJoinedByRequest => (
            "new_chat_members",
            "new_chat_members",
            json!(sender_id.map(|id| vec![user_or_stub(users, id)])),
        ),
        A::ChatDeleteUser(a) => (
            "left_chat_members",
            "left_chat_member",
            user_or_stub(users, a.user_id),
        ),
        A::ChatEditTitle(a) => ("new_chat_title", "new_chat_title", json!(a.title)),
        A::ChatEditPhoto(a) => (
            "new_chat_photo",
            "new_chat_photo",
            match &a.photo {
                tl::enums::Photo::Photo(photo) => {
                    photo_json_from_photo(photo, None).unwrap_or(Value::Null)
                }
                tl::enums::Photo::Empty(_) => Value::Null,
            },
        ),
        A::ChatDeletePhoto => ("delete_chat_photo", "delete_chat_photo", json!(true)),
        A::ChatCreate(_) => ("group_chat_created", "group_chat_created", json!(true)),
        A::ChannelCreate(_) => ("channel_chat_created", "channel_chat_created", json!(true)),
        A::ChatMigrateTo(a) => (
            "migrate_to_chat_id",
            "migrate_to_chat_id",
            json!(marked_channel_id(a.channel_id)),
        ),
        A::ChannelMigrateFrom(a) => (
            "migrate_from_chat_id",
            "migrate_from_chat_id",
            json!(marked_chat_id(a.chat_id)),
        ),
        // The pinned message is the one the service message replies to.
        A::PinMessage => (
            "pinned_message",
            "pinned_message_id",
            json!(match &m.reply_to {
                Some(tl::enums::MessageReplyHeader::Header(h)) => h.reply_to_msg_id,
                _ => None,
            }),
        ),
        A::GameScore(a) => ("game_high_score", "game_high_score", json!(a.score)),
        _ => return serde_json::Map::new(),
    };
    let mut map = serde_json::Map::new();
    map.insert("service".into(), json!(kind));
    map.insert(key.into(), value);
    map
}

/// The fields every non-empty message shares: identity, time, direction,
/// chat, sender and reply target.
#[allow(clippy::too_many_arguments)]
fn common_message_fields(
    id: i32,
    date: i32,
    outgoing: bool,
    from_id: Option<&tl::enums::Peer>,
    peer_id: &tl::enums::Peer,
    reply_to: Option<&tl::enums::MessageReplyHeader>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> serde_json::Map<String, Value> {
    let (from_user, sender_chat) = raw_sender_json(from_id, users, chats);
    let reply_to_message_id = match reply_to {
        Some(tl::enums::MessageReplyHeader::Header(h)) => h.reply_to_msg_id,
        _ => None,
    };
    let value = json!({
        "id": id,
        "date": (date != 0).then_some(date),
        "outgoing": outgoing,
        "chat": raw_peer_chat_json(peer_id, users, chats),
        "from_user": from_user,
        "sender_chat": sender_chat,
        "reply_to_message_id": reply_to_message_id,
    });
    let Value::Object(map) = value else {
        unreachable!("built as an object")
    };
    map
}

/// A message with only its identity, text and direction set: the stand-in
/// the send/edit replies build when the wire echoes less than a message.
pub(crate) fn bare_message(id: i32, chat_id: i64, text: &str, out: bool) -> tl::types::Message {
    tl::types::Message {
        out,
        mentioned: false,
        media_unread: false,
        silent: false,
        post: false,
        from_scheduled: false,
        legacy: false,
        edit_hide: false,
        pinned: false,
        noforwards: false,
        invert_media: false,
        offline: false,
        video_processing_pending: false,
        paid_suggested_post_stars: false,
        paid_suggested_post_ton: false,
        id,
        from_id: None,
        from_boosts_applied: None,
        from_rank: None,
        peer_id: peer_from_marked(chat_id),
        saved_peer_id: None,
        fwd_from: None,
        via_bot_id: None,
        via_business_bot_id: None,
        guestchat_via_from: None,
        reply_to: None,
        date: 0,
        message: text.to_string(),
        media: None,
        reply_markup: None,
        entities: None,
        views: None,
        forwards: None,
        replies: None,
        edit_date: None,
        post_author: None,
        grouped_id: None,
        reactions: None,
        restriction_reason: None,
        ttl_period: None,
        quick_reply_shortcut_id: None,
        effect: None,
        factcheck: None,
        report_delivery_until_date: None,
        paid_message_stars: None,
        suggested_post: None,
        schedule_repeat_period: None,
        summary_from_language: None,
        rich_message: None,
    }
}

/// The raw `Peer` a marked (Bot API) chat id stands for: users positive,
/// basic groups negative, channels below -10^12.
fn peer_from_marked(chat_id: i64) -> tl::enums::Peer {
    const CHANNEL_OFFSET: i64 = 1_000_000_000_000;
    if chat_id >= 0 {
        tl::enums::Peer::User(tl::types::PeerUser { user_id: chat_id })
    } else if chat_id <= -CHANNEL_OFFSET {
        tl::enums::Peer::Channel(tl::types::PeerChannel {
            channel_id: -chat_id - CHANNEL_OFFSET,
        })
    } else {
        tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: -chat_id })
    }
}

/// A raw `Peer`'s marked (Bot API) id — Pyrogram's `utils.get_peer_id`
/// shape (users plain, groups negative, channels `-100`-prefixed), the key
/// the dialog list pairs dialogs with their top messages by.
fn raw_peer_marked_id(peer: &tl::enums::Peer) -> i64 {
    match peer {
        tl::enums::Peer::User(p) => marked_user_id(p.user_id),
        tl::enums::Peer::Chat(p) => marked_chat_id(p.chat_id),
        tl::enums::Peer::Channel(p) => marked_channel_id(p.channel_id),
    }
}

/// A raw message's peer, the None of `messageEmpty` (exactly the entries
/// Pyrogram's `get_dialogs` skips when keying top messages).
fn message_peer_id(message: &tl::enums::Message) -> Option<&tl::enums::Peer> {
    match message {
        tl::enums::Message::Message(m) => Some(&m.peer_id),
        tl::enums::Message::Service(m) => Some(&m.peer_id),
        tl::enums::Message::Empty(_) => None,
    }
}

/// A raw TL dialog as schema `dialog` — Pyrogram's `Dialog._parse`
/// mapping: the conversation from the reply's peer lists (`Chat._parse_dialog`),
/// the top message looked up by the dialog's peer (marked id, `messageEmpty`
/// skipped → `null`, like Pyrogram's `messages.get(...)` miss) and the
/// unread/pinned counters riding the dialog itself.
pub fn dialog_json(
    dialog: &tl::types::Dialog,
    messages: &[tl::enums::Message],
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let chat_id = raw_peer_marked_id(&dialog.peer);
    let top_message = messages
        .iter()
        .find(|message| {
            message_peer_id(message).is_some_and(|peer| raw_peer_marked_id(peer) == chat_id)
        })
        .map(|message| raw_message_json(message, users, chats))
        .unwrap_or(Value::Null);
    versioned(json!({
        "chat": raw_peer_chat_json(&dialog.peer, users, chats),
        "top_message": top_message,
        "unread_messages_count": dialog.unread_count,
        "unread_mentions_count": dialog.unread_mentions_count,
        "unread_mark": dialog.unread_mark,
        "is_pinned": dialog.pinned,
    }))
}

/// The edited message echoed by a `messages.editMessage` reply — Pyrogram's
/// return value for `edit_message_text`.
///
/// The envelope (`updateEditMessage` / `updateEditChannelMessage`) carries
/// the edited message together with its peers. If Telegram does not echo it
/// (never observed), a message built from the call arguments keeps the
/// return contract.
pub fn edited_message_json(
    updates: &tl::enums::Updates,
    chat_id: i64,
    message_id: i32,
    text: &str,
) -> Value {
    let (updates, users, chats): (
        Option<&[tl::enums::Update]>,
        &[tl::enums::User],
        &[tl::enums::Chat],
    ) = match updates {
        tl::enums::Updates::Updates(u) => (Some(&u.updates), &u.users, &u.chats),
        tl::enums::Updates::Combined(u) => (Some(&u.updates), &u.users, &u.chats),
        _ => (None, &[], &[]),
    };

    if let Some(edited) = updates.and_then(|updates| {
        updates.iter().find_map(|update| match update {
            tl::enums::Update::EditMessage(u) => Some(&u.message),
            tl::enums::Update::EditChannelMessage(u) => Some(&u.message),
            _ => None,
        })
    }) {
        return raw_message_json(edited, users, chats);
    }

    // Not echoed (never observed): what the call itself knows.
    let message = bare_message(message_id, chat_id, text, true);
    raw_message_json(&tl::enums::Message::Message(message), &[], &[])
}

/// The update list and peer lists of a full `Updates` envelope (none for the
/// short forms).
fn updates_parts(
    updates: &tl::enums::Updates,
) -> (
    Option<&[tl::enums::Update]>,
    &[tl::enums::User],
    &[tl::enums::Chat],
) {
    match updates {
        tl::enums::Updates::Updates(u) => (Some(&u.updates), &u.users, &u.chats),
        tl::enums::Updates::Combined(u) => (Some(&u.updates), &u.users, &u.chats),
        _ => (None, &[], &[]),
    }
}

/// The message a new-message update carries; other updates riding along
/// (`updateReadHistory`, …) carry none.
fn new_message(update: &tl::enums::Update) -> Option<&tl::enums::Message> {
    match update {
        tl::enums::Update::NewMessage(u) => Some(&u.message),
        tl::enums::Update::NewChannelMessage(u) => Some(&u.message),
        tl::enums::Update::NewScheduledMessage(u) => Some(&u.message),
        _ => None,
    }
}

/// The first new message of an `Updates` reply as schema `message`: the
/// service message an action such as a pin produces, if any.
pub fn first_new_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    let message = list?.iter().find_map(new_message)?;
    Some(raw_message_json(message, users, chats))
}

/// The message echoed by a `messages.sendMessage` / `messages.sendMedia`
/// reply — the send-path mirror of `edited_message_json` and Pyrogram's
/// return value for `send_message` / the media send methods.
///
/// The envelope (`updateNewMessage` / `updateNewChannelMessage`, and
/// `updateNewScheduledMessage` for scheduled sends) carries the sent message
/// together with its peers; when several messages are echoed, the one bound
/// to our `random_id` (via `updateMessageId`) is picked. If Telegram does
/// not echo the message (never observed), a message built from the call
/// arguments keeps the return contract — with `media_kind` picking the
/// media kind and caption routing for media sends (`None` = a text send).
pub fn sent_message_json(
    updates: &tl::enums::Updates,
    chat_id: i64,
    text: &str,
    reply_to_message_id: Option<i32>,
    random_id: i64,
    media_kind: Option<&str>,
) -> Value {
    if let tl::enums::Updates::UpdateShortSentMessage(short) = updates {
        return short_sent_message_json(short, chat_id, text, reply_to_message_id);
    }

    let (list, users, chats) = updates_parts(updates);

    if let Some(list) = list {
        let candidates: Vec<&tl::enums::Message> = list.iter().filter_map(new_message).collect();
        let message = match candidates.len() {
            1 => candidates.first().copied(),
            0 => None,
            // Several messages echoed: bind ours through the `updateMessageId`
            // the wire pairs with our `random_id`.
            _ => list
                .iter()
                .find_map(|update| match update {
                    tl::enums::Update::MessageId(u) if u.random_id == random_id => Some(u.id),
                    _ => None,
                })
                .and_then(|id| candidates.iter().copied().find(|m| m.id() == id)),
        };
        if let Some(message) = message {
            return raw_message_json(message, users, chats);
        }
    }

    // Fallback (never observed): the id may at least be known from the
    // `updateMessageId` pair; everything else comes from the call arguments.
    let message_id = list
        .and_then(|list| {
            list.iter().find_map(|update| match update {
                tl::enums::Update::MessageId(u) if u.random_id == random_id => Some(u.id),
                _ => None,
            })
        })
        .unwrap_or(0);

    let message = bare_message(message_id, chat_id, text, true);
    let mut value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    value["reply_to_message_id"] = json!(reply_to_message_id);
    if let Some(kind) = media_kind {
        // The call itself knows which kind of media this was.
        let (text, caption) = text_and_caption(&json!(kind), text);
        value["media"] = json!(kind);
        value["text"] = json!(text);
        value["caption"] = json!(caption);
    }
    value
}

/// The `updateShortSentMessage` echo of a private-chat send as schema
/// `message`. The wire carries the id, date, media, entities and `out` flag
/// of what was sent but no peer list and no `from_id` — the caller patches
/// the chat in from its caches (grammers leaves the sender unset on its
/// short-sent messages too).
pub fn short_sent_message_json(
    short: &tl::types::UpdateShortSentMessage,
    chat_id: i64,
    text: &str,
    reply_to_message_id: Option<i32>,
) -> Value {
    let mut message = bare_message(short.id, chat_id, text, short.out);
    message.date = short.date;
    message.media = short.media.clone();
    message.entities = short.entities.clone();
    let mut value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    value["reply_to_message_id"] = json!(reply_to_message_id);
    // No peer list rides the short echo: the caller fills the chat.
    value["chat"] = Value::Null;
    value
}

/// A raw channel participant (supergroup/channel) as schema `chat_member`.
pub fn channel_member_json(
    participant: &tl::enums::ChannelParticipant,
    users: &[tl::enums::User],
) -> Value {
    let (user_id, status, privileges, banned_rights) = match participant {
        tl::enums::ChannelParticipant::Creator(p) => (
            p.user_id,
            MEMBER_STATUS_OWNER,
            admin_rights_json(&p.admin_rights),
            Value::Null,
        ),
        tl::enums::ChannelParticipant::Admin(p) => (
            p.user_id,
            MEMBER_STATUS_ADMIN,
            admin_rights_json(&p.admin_rights),
            Value::Null,
        ),
        tl::enums::ChannelParticipant::Participant(p) => {
            (p.user_id, MEMBER_STATUS_MEMBER, Value::Null, Value::Null)
        }
        tl::enums::ChannelParticipant::ParticipantSelf(p) => {
            (p.user_id, MEMBER_STATUS_MEMBER, Value::Null, Value::Null)
        }
        tl::enums::ChannelParticipant::Banned(p) => {
            let user_id = match &p.peer {
                tl::enums::Peer::User(peer) => peer.user_id,
                tl::enums::Peer::Chat(peer) => peer.chat_id,
                tl::enums::Peer::Channel(peer) => peer.channel_id,
            };
            let banned = banned_rights_json(&p.banned_rights);
            let tl::enums::ChatBannedRights::Rights(rights) = &p.banned_rights;
            let status = if rights.view_messages {
                MEMBER_STATUS_BANNED
            } else {
                MEMBER_STATUS_RESTRICTED
            };
            (user_id, status, Value::Null, banned)
        }
        tl::enums::ChannelParticipant::Left(p) => {
            let user_id = match &p.peer {
                tl::enums::Peer::User(peer) => peer.user_id,
                tl::enums::Peer::Chat(peer) => peer.chat_id,
                tl::enums::Peer::Channel(peer) => peer.channel_id,
            };
            (user_id, MEMBER_STATUS_LEFT, Value::Null, Value::Null)
        }
    };

    versioned(json!({
        "status": status,
        "user": user_by_id(users, user_id),
        "privileges": privileges,
        "banned_rights": banned_rights,
    }))
}

/// A raw basic-group participant as schema `chat_member`.
pub fn chat_member_json(
    participant: &tl::enums::ChatParticipant,
    users: &[tl::enums::User],
) -> Value {
    let (user_id, status) = match participant {
        tl::enums::ChatParticipant::Creator(p) => (p.user_id, MEMBER_STATUS_OWNER),
        tl::enums::ChatParticipant::Admin(p) => (p.user_id, MEMBER_STATUS_ADMIN),
        tl::enums::ChatParticipant::Participant(p) => (p.user_id, MEMBER_STATUS_MEMBER),
    };

    versioned(json!({
        "status": status,
        "user": user_by_id(users, user_id),
        "privileges": Value::Null,
        "banned_rights": Value::Null,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn avatar_photo(dc_id: i32) -> tl::enums::UserProfilePhoto {
        tl::enums::UserProfilePhoto::Photo(tl::types::UserProfilePhoto {
            has_video: false,
            personal: false,
            photo_id: 0x1234,
            stripped_thumb: None,
            dc_id,
        })
    }

    fn raw_user(photo: Option<tl::enums::UserProfilePhoto>) -> tl::enums::User {
        tl::enums::User::User(tl::types::User {
            is_self: false,
            contact: false,
            mutual_contact: false,
            deleted: false,
            bot: false,
            bot_chat_history: false,
            bot_nochats: false,
            verified: false,
            restricted: false,
            min: false,
            bot_inline_geo: false,
            support: false,
            scam: false,
            apply_min_photo: false,
            fake: false,
            bot_attach_menu: false,
            premium: false,
            attach_menu_enabled: false,
            bot_can_edit: false,
            close_friend: false,
            stories_hidden: false,
            stories_unavailable: false,
            contact_require_premium: false,
            bot_business: false,
            bot_has_main_app: false,
            bot_forum_view: false,
            bot_forum_can_manage_topics: false,
            bot_can_manage_bots: false,
            bot_guestchat: false,
            bot_guard: false,
            id: 42,
            access_hash: None,
            first_name: Some("Alice".to_string()),
            last_name: None,
            username: Some("alice".to_string()),
            phone: None,
            photo,
            status: None,
            bot_info_version: None,
            restriction_reason: None,
            bot_inline_placeholder: None,
            lang_code: None,
            emoji_status: None,
            usernames: None,
            stories_max_id: None,
            color: None,
            profile_color: None,
            bot_active_users: None,
            bot_verification_icon: None,
            send_paid_messages_stars: None,
        })
    }

    /// Pyrogram's `dc_id` contract: the datacenter of the profile photo, so
    /// `null` for users without one.
    #[test]
    fn raw_user_dc_id_comes_from_the_avatar() {
        assert_eq!(
            raw_user_json(&raw_user(Some(avatar_photo(4)))).pointer("/dc_id"),
            Some(&json!(4))
        );
        assert_eq!(
            raw_user_json(&raw_user(Some(tl::enums::UserProfilePhoto::Empty))).pointer("/dc_id"),
            Some(&Value::Null)
        );
        assert_eq!(
            raw_user_json(&raw_user(None)).pointer("/dc_id"),
            Some(&Value::Null)
        );
        assert_eq!(
            raw_user_json(&tl::enums::User::Empty(tl::types::UserEmpty { id: 1 }))
                .pointer("/dc_id"),
            Some(&Value::Null)
        );
    }

    fn tl_group(id: i64, title: &str) -> tl::enums::Chat {
        tl::enums::Chat::Chat(tl::types::Chat {
            creator: false,
            left: false,
            deactivated: false,
            call_active: false,
            call_not_empty: false,
            noforwards: false,
            id,
            title: title.to_string(),
            photo: tl::enums::ChatPhoto::Empty,
            participants_count: 2,
            date: 0,
            version: 0,
            migrated_to: None,
            admin_rights: None,
            default_banned_rights: None,
        })
    }

    fn tl_channel(id: i64, title: &str, megagroup: bool) -> tl::enums::Chat {
        tl::enums::Chat::Channel(tl::types::Channel {
            creator: false,
            left: false,
            broadcast: !megagroup,
            verified: false,
            megagroup,
            restricted: false,
            signatures: false,
            min: false,
            scam: false,
            has_link: false,
            has_geo: false,
            slowmode_enabled: false,
            call_active: false,
            call_not_empty: false,
            fake: false,
            gigagroup: false,
            noforwards: false,
            join_to_send: false,
            join_request: false,
            forum: false,
            stories_hidden: false,
            stories_hidden_min: false,
            stories_unavailable: false,
            signature_profiles: false,
            autotranslation: false,
            broadcast_messages_allowed: false,
            monoforum: false,
            forum_tabs: false,
            id,
            access_hash: None,
            title: title.to_string(),
            username: None,
            photo: tl::enums::ChatPhoto::Empty,
            date: 0,
            restriction_reason: None,
            admin_rights: None,
            banned_rights: None,
            default_banned_rights: None,
            participants_count: None,
            usernames: None,
            stories_max_id: None,
            color: None,
            profile_color: None,
            emoji_status: None,
            level: None,
            subscription_until_date: None,
            bot_verification_icon: None,
            send_paid_messages_stars: None,
            linked_monoforum_id: None,
        })
    }

    fn tl_message(
        id: i32,
        text: &str,
        peer: tl::enums::Peer,
        from_id: Option<tl::enums::Peer>,
        out: bool,
    ) -> tl::enums::Message {
        tl::enums::Message::Message(tl::types::Message {
            out,
            mentioned: false,
            media_unread: false,
            silent: false,
            post: false,
            from_scheduled: false,
            legacy: false,
            edit_hide: false,
            pinned: false,
            noforwards: false,
            invert_media: false,
            offline: false,
            video_processing_pending: false,
            paid_suggested_post_stars: false,
            paid_suggested_post_ton: false,
            id,
            from_id,
            from_boosts_applied: None,
            from_rank: None,
            peer_id: peer,
            saved_peer_id: None,
            fwd_from: None,
            via_bot_id: None,
            via_business_bot_id: None,
            guestchat_via_from: None,
            reply_to: None,
            date: 60,
            message: text.to_string(),
            media: None,
            reply_markup: None,
            entities: None,
            views: None,
            forwards: None,
            replies: None,
            edit_date: None,
            post_author: None,
            grouped_id: None,
            reactions: None,
            restriction_reason: None,
            ttl_period: None,
            quick_reply_shortcut_id: None,
            effect: None,
            factcheck: None,
            report_delivery_until_date: None,
            paid_message_stars: None,
            suggested_post: None,
            schedule_repeat_period: None,
            summary_from_language: None,
            rich_message: None,
        })
    }

    fn edit_envelope(
        message: tl::enums::Message,
        users: Vec<tl::enums::User>,
        chats: Vec<tl::enums::Chat>,
        channel: bool,
    ) -> tl::enums::Updates {
        let update = if channel {
            tl::enums::Update::EditChannelMessage(tl::types::UpdateEditChannelMessage {
                message,
                pts: 1,
                pts_count: 1,
            })
        } else {
            tl::enums::Update::EditMessage(tl::types::UpdateEditMessage {
                message,
                pts: 1,
                pts_count: 1,
            })
        };
        tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![update],
            users,
            chats,
            date: 0,
            seq: 0,
        })
    }

    /// Pyrogram's private-chat shape: the user's side of the conversation
    /// with the marked id and `private`/`bot` typing.
    #[test]
    fn raw_user_chat_json_marks_the_id_and_types_the_user() {
        let value = raw_user_chat_json(&raw_user(None));
        assert_eq!(value.pointer("/id"), Some(&json!(42)));
        assert_eq!(value.pointer("/type"), Some(&json!("private")));
        assert_eq!(value.pointer("/first_name"), Some(&json!("Alice")));
        assert_eq!(value.pointer("/last_name"), Some(&Value::Null));

        let mut bot = raw_user(None);
        let tl::enums::User::User(u) = &mut bot else {
            unreachable!()
        };
        u.bot = true;
        assert_eq!(
            raw_user_chat_json(&bot).pointer("/type"),
            Some(&json!("bot"))
        );
    }

    /// Basic groups keep `group`, channels split `channel`/`supergroup` by
    /// the megagroup flag — with Pyrogram's marked ids.
    #[test]
    fn raw_chat_json_types_groups_channels_and_supergroups() {
        assert_eq!(
            raw_chat_json(&tl_group(7, "Pals")).pointer("/id"),
            Some(&json!(-7))
        );
        assert_eq!(
            raw_chat_json(&tl_group(7, "Pals")).pointer("/type"),
            Some(&json!("group"))
        );
        let supergroup = raw_chat_json(&tl_channel(7, "Team", true));
        assert_eq!(supergroup.pointer("/id"), Some(&json!(-1000000000007i64)));
        assert_eq!(supergroup.pointer("/type"), Some(&json!("supergroup")));
        assert_eq!(
            raw_chat_json(&tl_channel(9, "News", false)).pointer("/type"),
            Some(&json!("channel"))
        );
    }

    /// The edit reply carries the edited message plus its peers: the schema
    /// message must come out with marked ids, the chat typed from the
    /// envelope's chat list and the sender as `from_user`.
    #[test]
    fn edited_message_json_extracts_the_edited_message() {
        let users = vec![raw_user(None)];
        let chats = vec![tl_channel(7, "Team", true)];
        let message = tl_message(
            5,
            "v2",
            tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
            Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
            true,
        );

        let value = edited_message_json(
            &edit_envelope(message, users, chats, true),
            -1000000000007,
            5,
            "v2",
        );
        assert_eq!(value.pointer("/id"), Some(&json!(5)));
        assert_eq!(value.pointer("/text"), Some(&json!("v2")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
        assert_eq!(value.pointer("/from_user/id"), Some(&json!(42)));
    }

    /// Private chats and basic groups route through the envelope's user /
    /// chat lists the same way.
    #[test]
    fn edited_message_json_marks_private_chats_and_groups() {
        let value = edited_message_json(
            &edit_envelope(
                tl_message(
                    3,
                    "v2",
                    tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                    Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
                    true,
                ),
                vec![raw_user(None)],
                vec![],
                false,
            ),
            42,
            3,
            "v2",
        );
        assert_eq!(value.pointer("/chat/id"), Some(&json!(42)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("private")));

        let group = edited_message_json(
            &edit_envelope(
                tl_message(
                    4,
                    "v2",
                    tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: 7 }),
                    Some(tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: 7 })),
                    true,
                ),
                vec![],
                vec![tl_group(7, "Pals")],
                false,
            ),
            -7,
            4,
            "v2",
        );
        // anonymous group admin: sender goes to `sender_chat`
        assert_eq!(group.pointer("/from_user"), Some(&Value::Null));
        assert_eq!(group.pointer("/sender_chat/type"), Some(&json!("group")));
        assert_eq!(group.pointer("/chat/id"), Some(&json!(-7)));
    }

    /// A reply that does not echo the message (never observed) still keeps
    /// the return contract with what the call itself knows.
    #[test]
    fn edited_message_json_falls_back_to_the_call_arguments() {
        let value = edited_message_json(&tl::enums::Updates::TooLong, -100123, 9, "v3");
        assert_eq!(value.pointer("/id"), Some(&json!(9)));
        assert_eq!(value.pointer("/text"), Some(&json!("v3")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
    }

    /// The text/caption contract of `message_json`, applied to raw messages.
    #[test]
    fn raw_message_json_keeps_the_text_caption_contract() {
        let mut media = tl_message(
            5,
            "a photo",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut media else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Empty);
        // messageMediaEmpty is no media: the text stays a text.
        assert_eq!(
            raw_message_json(&media, &[], &[]).pointer("/text"),
            Some(&json!("a photo"))
        );

        let tl::enums::Message::Message(m) = &mut media else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
            value: 3,
            emoticon: "🎲".into(),
            game_outcome: None,
        }));
        let with_media = raw_message_json(&media, &[], &[]);
        assert_eq!(with_media.pointer("/text"), Some(&Value::Null));
        assert_eq!(with_media.pointer("/caption"), Some(&json!("a photo")));
        assert_eq!(with_media.pointer("/media"), Some(&json!("dice")));

        // Media Pyrogram has no type for is no media: the text stays a text.
        let tl::enums::Message::Message(m) = &mut media else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Unsupported);
        let unknown = raw_message_json(&media, &[], &[]);
        assert_eq!(unknown.pointer("/text"), Some(&json!("a photo")));
        assert_eq!(unknown.pointer("/caption"), Some(&Value::Null));
        assert_eq!(unknown.pointer("/media"), Some(&json!(false)));
    }

    fn web_page_media(webpage: tl::enums::WebPage) -> tl::enums::MessageMedia {
        tl::enums::MessageMedia::WebPage(tl::types::MessageMediaWebPage {
            force_large_media: false,
            force_small_media: false,
            manual: false,
            safe: true,
            webpage,
        })
    }

    /// A link preview leaves the message a text (`filters.text` matches)
    /// and rides along as `web_page`; a pending preview is no media.
    #[test]
    fn link_previews_keep_the_message_a_text() {
        let mut message = tl_message(
            5,
            "see https://example.com",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(web_page_media(tl::enums::WebPage::Page(
            tl::types::WebPage {
                has_large_media: false,
                video_cover_photo: false,
                id: 77,
                url: "https://example.com/".into(),
                display_url: "example.com".into(),
                hash: 0,
                r#type: Some("article".into()),
                site_name: Some("Example".into()),
                title: Some("Example Domain".into()),
                description: None,
                photo: None,
                embed_url: None,
                embed_type: None,
                embed_width: None,
                embed_height: None,
                duration: None,
                author: None,
                document: None,
                cached_page: None,
                attributes: None,
            },
        )));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(
            value.pointer("/text"),
            Some(&json!("see https://example.com"))
        );
        assert_eq!(value.pointer("/caption"), Some(&Value::Null));
        assert_eq!(value.pointer("/media"), Some(&json!("web_page")));
        assert_eq!(value.pointer("/web_page/id"), Some(&json!("77")));
        assert_eq!(
            value.pointer("/web_page/title"),
            Some(&json!("Example Domain"))
        );

        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(web_page_media(tl::enums::WebPage::Pending(
            tl::types::WebPagePending {
                id: 77,
                url: None,
                date: 0,
            },
        )));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(
            value.pointer("/text"),
            Some(&json!("see https://example.com"))
        );
        assert_eq!(value.pointer("/media"), Some(&json!(false)));
        assert_eq!(value.pointer("/web_page"), Some(&Value::Null));
    }

    /// A message's inline keyboard rides along as the rows dialect the
    /// Python layer serializes keyboards into — callback and url buttons
    /// only, the kinds with a Pyrogram-dialect type; no markup stays
    /// `None`, and so does any other markup family.
    #[test]
    fn raw_message_json_carries_the_inline_keyboard() {
        let mut message = tl_message(
            5,
            "hi",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.reply_markup = Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(
            tl::types::ReplyInlineMarkup {
                rows: vec![tl::enums::KeyboardButtonRow::Row(
                    tl::types::KeyboardButtonRow {
                        buttons: vec![
                            tl::enums::KeyboardButton::Callback(
                                tl::types::KeyboardButtonCallback {
                                    requires_password: false,
                                    style: None,
                                    text: "A".to_string(),
                                    data: b"a".to_vec(),
                                },
                            ),
                            tl::enums::KeyboardButton::Url(tl::types::KeyboardButtonUrl {
                                style: None,
                                text: "B".to_string(),
                                url: "https://x".to_string(),
                            }),
                        ],
                    },
                )],
            },
        ));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(
            value.pointer("/reply_markup/inline_keyboard"),
            Some(&json!([
                [{"text": "A", "callback_data": "a"}, {"text": "B", "url": "https://x"}]
            ]))
        );

        let plain = tl_message(
            6,
            "hi",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        assert_eq!(
            raw_message_json(&plain, &[], &[]).pointer("/reply_markup"),
            Some(&Value::Null)
        );
    }

    /// A deleted message answers the id lookups as `messageEmpty`: the id
    /// with Pyrogram's `empty` flag and nothing else (what a vanished
    /// reply-to surfaces as).
    #[test]
    fn raw_message_json_marks_deleted_messages_empty() {
        let value = raw_message_json(
            &tl::enums::Message::Empty(tl::types::MessageEmpty {
                peer_id: None,
                id: 9,
            }),
            &[],
            &[],
        );
        assert_eq!(value.pointer("/id"), Some(&json!(9)));
        assert_eq!(value.pointer("/empty"), Some(&json!(true)));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/chat"), Some(&Value::Null));
    }

    /// The `messages.getMessages` / `channels.getMessages` envelope: every
    /// variant that can answer an id lookup carries the messages plus the
    /// peer lists the converter needs to type them.
    #[test]
    fn messages_envelope_parts_extracts_the_lists() {
        let message = tl_message(
            5,
            "hello",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
            false,
        );
        let res = tl::enums::messages::Messages::Messages(tl::types::messages::Messages {
            messages: vec![message.clone()],
            topics: Vec::new(),
            chats: Vec::new(),
            users: vec![raw_user(None)],
        });
        let (messages, users, chats) = messages_envelope_parts(&res);
        assert_eq!(messages.len(), 1);
        assert_eq!(users.len(), 1);
        assert!(chats.is_empty());
        // the messages convert with the envelope's peers, like every
        // other raw path
        let value = raw_message_json(&messages[0], &users, &chats);
        assert_eq!(value.pointer("/id"), Some(&json!(5)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(42)));

        let slice = tl::enums::messages::Messages::Slice(tl::types::messages::MessagesSlice {
            inexact: false,
            count: 1,
            next_rate: None,
            offset_id_offset: None,
            search_flood: None,
            messages: vec![message],
            topics: Vec::new(),
            chats: Vec::new(),
            users: Vec::new(),
        });
        assert_eq!(messages_envelope_parts(&slice).0.len(), 1);

        let not_modified =
            tl::enums::messages::Messages::NotModified(tl::types::messages::MessagesNotModified {
                count: 0,
            });
        let (messages, users, chats) = messages_envelope_parts(&not_modified);
        assert!(messages.is_empty() && users.is_empty() && chats.is_empty());
    }

    fn new_message_envelope(
        messages: Vec<tl::enums::Message>,
        users: Vec<tl::enums::User>,
        chats: Vec<tl::enums::Chat>,
        channel: bool,
        random_ids: &[i64],
    ) -> tl::enums::Updates {
        let mut updates = Vec::new();
        // `updateMessageId` binds the random ids to the message ids, in order.
        for (random_id, message) in random_ids.iter().zip(messages.iter()) {
            updates.push(tl::enums::Update::MessageId(tl::types::UpdateMessageId {
                id: message.id(),
                random_id: *random_id,
            }));
        }
        for message in messages {
            updates.push(if channel {
                tl::enums::Update::NewChannelMessage(tl::types::UpdateNewChannelMessage {
                    message,
                    pts: 1,
                    pts_count: 1,
                })
            } else {
                tl::enums::Update::NewMessage(tl::types::UpdateNewMessage {
                    message,
                    pts: 1,
                    pts_count: 1,
                })
            });
        }
        tl::enums::Updates::Updates(tl::types::Updates {
            updates,
            users,
            chats,
            date: 0,
            seq: 0,
        })
    }

    /// Group sends echo the full `Updates` with users/chats: the schema
    /// message must come out with the chat typed from the envelope's chat
    /// list and the sender as `from_user`, like the edit path.
    #[test]
    fn sent_message_json_extracts_the_sent_message() {
        let message = tl_message(
            5,
            "hello",
            tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
            Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
            true,
        );
        let value = sent_message_json(
            &new_message_envelope(
                vec![message],
                vec![raw_user(None)],
                vec![tl_channel(7, "Team", true)],
                true,
                &[77],
            ),
            -1000000000007,
            "hello",
            None,
            77,
            None,
        );
        assert_eq!(value.pointer("/id"), Some(&json!(5)));
        assert_eq!(value.pointer("/text"), Some(&json!("hello")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
        assert_eq!(value.pointer("/from_user/id"), Some(&json!(42)));
    }

    /// When several messages are echoed at once, the one bound to our
    /// `random_id` through `updateMessageId` is the one returned.
    #[test]
    fn sent_message_json_binds_ours_by_random_id() {
        let message = |id: i32, text: &str| {
            tl_message(
                id,
                text,
                tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                None,
                true,
            )
        };
        let value = sent_message_json(
            &new_message_envelope(
                vec![message(3, "first"), message(9, "second")],
                vec![raw_user(None)],
                vec![],
                false,
                &[11, 22],
            ),
            42,
            "second",
            None,
            22,
            None,
        );
        assert_eq!(value.pointer("/id"), Some(&json!(9)));
        assert_eq!(value.pointer("/text"), Some(&json!("second")));
    }

    /// Private sends reply with `updateShortSentMessage`: the wire fields
    /// (id, date, out, media) with the input's text and reply, and the chat
    /// left for the caller to patch (the echo carries no peer list).
    #[test]
    fn short_sent_message_json_builds_the_wire_fields() {
        let short = tl::types::UpdateShortSentMessage {
            out: true,
            id: 12,
            pts: 1,
            pts_count: 1,
            date: 60,
            media: None,
            entities: None,
            ttl_period: None,
        };
        let value = short_sent_message_json(&short, 42, "hi", Some(3));
        assert_eq!(value.pointer("/id"), Some(&json!(12)));
        assert_eq!(value.pointer("/text"), Some(&json!("hi")));
        assert_eq!(value.pointer("/date"), Some(&json!(60)));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/reply_to_message_id"), Some(&json!(3)));
        assert_eq!(value.pointer("/media"), Some(&json!(false)));
        assert_eq!(value.pointer("/chat"), Some(&Value::Null));

        // media echo routes the text to `caption`, like every other media
        // message.
        let media = tl::types::UpdateShortSentMessage {
            out: true,
            id: 13,
            pts: 1,
            pts_count: 1,
            date: 60,
            media: Some(tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
                value: 3,
                emoticon: "🎲".into(),
                game_outcome: None,
            })),
            entities: None,
            ttl_period: None,
        };
        let value = short_sent_message_json(&media, 42, "a photo", None);
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("a photo")));
        assert_eq!(value.pointer("/media"), Some(&json!("dice")));
    }

    /// `sent_message_json` also routes the short echo through the envelope
    /// it arrives in.
    #[test]
    fn sent_message_json_routes_the_short_sent_echo() {
        let value = sent_message_json(
            &tl::enums::Updates::UpdateShortSentMessage(tl::types::UpdateShortSentMessage {
                out: true,
                id: 12,
                pts: 1,
                pts_count: 1,
                date: 60,
                media: None,
                entities: None,
                ttl_period: None,
            }),
            42,
            "hi",
            None,
            7,
            None,
        );
        assert_eq!(value.pointer("/id"), Some(&json!(12)));
        assert_eq!(value.pointer("/chat"), Some(&Value::Null));
    }

    /// A reply that does not echo the message (never observed) still keeps
    /// the return contract with what the call itself knows.
    #[test]
    fn sent_message_json_falls_back_to_the_call_arguments() {
        let value = sent_message_json(&tl::enums::Updates::TooLong, -100123, "v3", None, 7, None);
        assert_eq!(value.pointer("/id"), Some(&json!(0)));
        assert_eq!(value.pointer("/text"), Some(&json!("v3")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
    }

    // -- photo media tier ----------------------------------------------------

    /// A raw TL photo (sizes in wire order, mixed kinds) with the file ids a
    /// Pyrogram `Photo` would expose.
    fn tl_photo_media() -> tl::types::MessageMediaPhoto {
        tl::types::MessageMediaPhoto {
            spoiler: false,
            live_photo: false,
            photo: Some(tl::enums::Photo::Photo(tl::types::Photo {
                has_stickers: false,
                id: 5253894098511084693,
                access_hash: -7539493366264245473,
                file_reference: b"reference".to_vec(),
                date: 60,
                sizes: vec![
                    // Stripped sizes carry no dimensions and never qualify.
                    tl::enums::PhotoSize::PhotoStrippedSize(tl::types::PhotoStrippedSize {
                        r#type: "i".to_string(),
                        bytes: vec![1, 2, 3],
                    }),
                    // A progressive size counts at its biggest part.
                    tl::enums::PhotoSize::Progressive(tl::types::PhotoSizeProgressive {
                        r#type: "f".to_string(),
                        w: 1280,
                        h: 720,
                        sizes: vec![1000, 4200, 7000],
                    }),
                    tl::enums::PhotoSize::Size(tl::types::PhotoSize {
                        r#type: "m".to_string(),
                        w: 320,
                        h: 180,
                        size: 1200,
                    }),
                    // The main size: the largest of them all.
                    tl::enums::PhotoSize::Size(tl::types::PhotoSize {
                        r#type: "x".to_string(),
                        w: 1280,
                        h: 720,
                        size: 8400,
                    }),
                ],
                video_sizes: None,
                dc_id: 2,
            })),
            ttl_seconds: None,
            video: None,
        }
    }

    /// The schema photo mirrors Pyrogram's `Photo`: the largest size's
    /// dimensions, the packed `file_id` bound to that size, and one thumbnail
    /// per *plain* size below it (progressive ones never become thumbs),
    /// each with its own packed `file_id`.
    #[test]
    fn photo_media_json_builds_the_pyrogram_photo() {
        let value = photo_media_json(&tl_photo_media()).expect("photo present");
        assert_eq!(value.pointer("/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/height"), Some(&json!(720)));
        assert_eq!(value.pointer("/file_size"), Some(&json!(8400)));
        assert_eq!(value.pointer("/date"), Some(&json!(60)));

        // The golden packer (file_id.rs) pins these exact strings.
        assert_eq!(
            value.pointer("/file_id").and_then(Value::as_str),
            Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
        );
        assert_eq!(
            value.pointer("/file_unique_id").and_then(Value::as_str),
            Some("AgADlTxGpdiU6Ug")
        );

        // Only the "m" size becomes a thumbnail (progressive never does,
        // and the largest is not its own thumb), with its own file_id.
        let thumbs = value
            .pointer("/thumbs")
            .and_then(Value::as_array)
            .expect("thumbs");
        assert_eq!(thumbs.len(), 1);
        assert_eq!(thumbs[0].pointer("/width"), Some(&json!(320)));
        assert_eq!(thumbs[0].pointer("/height"), Some(&json!(180)));
        assert_eq!(thumbs[0].pointer("/file_size"), Some(&json!(1200)));
        assert_eq!(
            thumbs[0].pointer("/file_id").and_then(Value::as_str),
            Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA20ABx4E")
        );
        // Pyrogram gives every thumbnail the photo's unique id.
        assert_eq!(
            thumbs[0].pointer("/file_unique_id").and_then(Value::as_str),
            Some("AgADlTxGpdiU6Ug")
        );
    }

    /// A photo whose only real size is progressive has a main size but no
    /// plain sizes, hence no thumbs.
    #[test]
    fn photo_media_json_handles_progressive_only_photos() {
        let mut media = tl_photo_media();
        let Some(tl::enums::Photo::Photo(photo)) = media.photo.as_mut() else {
            unreachable!()
        };
        photo
            .sizes
            .retain(|size| !matches!(size, tl::enums::PhotoSize::Size(_)));
        let value = photo_media_json(&media).expect("photo present");
        assert_eq!(value.pointer("/file_size"), Some(&json!(7000)));
        assert_eq!(value.pointer("/thumbs"), Some(&Value::Null));
    }

    /// A photo message keeps the `photo` media kind even when the photo
    /// object is empty — Pyrogram sets `Message.media` first.
    #[test]
    fn photo_media_json_handles_empty_photos() {
        let empty = tl::types::MessageMediaPhoto {
            spoiler: false,
            live_photo: false,
            photo: Some(tl::enums::Photo::Empty(tl::types::PhotoEmpty { id: 5 })),
            ttl_seconds: None,
            video: None,
        };
        assert!(photo_media_json(&empty).is_none());

        // Still routed as a photo through `raw_message_json`.
        let mut message = tl_message(
            5,
            "a caption",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Photo(empty));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("photo")));
        assert_eq!(value.pointer("/photo"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
    }

    // -- poll media tier ------------------------------------------------------

    /// A raw `messageMediaPoll` with three numbered answers.
    fn tl_poll_media(quiz: bool) -> tl::types::MessageMediaPoll {
        let answer = |i: u8, text: &str| {
            tl::enums::PollAnswer::Answer(tl::types::PollAnswer {
                text: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                    text: text.to_string(),
                    entities: Vec::new(),
                }),
                option: vec![i],
                media: None,
                added_by: None,
                date: None,
            })
        };
        tl::types::MessageMediaPoll {
            poll: tl::enums::Poll::Poll(tl::types::Poll {
                id: 123456789,
                closed: false,
                public_voters: false,
                multiple_choice: !quiz,
                quiz,
                open_answers: false,
                revoting_disabled: false,
                shuffle_answers: false,
                hide_results_until_close: false,
                creator: false,
                subscribers_only: false,
                question: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                    text: "Is this a poll question?".to_string(),
                    entities: Vec::new(),
                }),
                answers: vec![answer(0, "Yes"), answer(1, "Maybe"), answer(2, "No")],
                close_period: Some(300),
                close_date: Some(200),
                countries_iso2: None,
                hash: 0,
            }),
            results: tl::enums::PollResults::Results(Box::new(tl::types::PollResults {
                min: false,
                has_unread_votes: false,
                can_view_stats: false,
                results: None,
                total_voters: Some(0),
                recent_voters: None,
                solution: if quiz { Some("Nope".to_string()) } else { None },
                solution_entities: if quiz {
                    Some(vec![tl::enums::MessageEntity::Bold(
                        tl::types::MessageEntityBold {
                            offset: 0,
                            length: 4,
                        },
                    )])
                } else {
                    None
                },
                solution_media: None,
            })),
            attached_media: None,
        }
    }

    /// The schema poll mirrors Pyrogram's `Poll._parse` for the fresh send
    /// echo: the id stringed, the anonymous flag inverted into
    /// `public_voters`, no votes reported yet.
    #[test]
    fn poll_media_json_builds_the_pyrogram_poll() {
        let value = poll_media_json(&tl_poll_media(false));
        assert_eq!(value.pointer("/id"), Some(&json!("123456789")));
        assert_eq!(
            value.pointer("/question"),
            Some(&json!("Is this a poll question?"))
        );
        assert_eq!(value.pointer("/is_anonymous"), Some(&json!(true)));
        assert_eq!(value.pointer("/type"), Some(&json!("regular")));
        assert_eq!(
            value.pointer("/allows_multiple_answers"),
            Some(&json!(true))
        );
        assert_eq!(value.pointer("/total_voter_count"), Some(&json!(0)));
        assert_eq!(value.pointer("/is_closed"), Some(&json!(false)));
        assert_eq!(value.pointer("/open_period"), Some(&json!(300)));
        assert_eq!(value.pointer("/close_date"), Some(&json!(200)));
        assert_eq!(value.pointer("/chosen_option_id"), Some(&Value::Null));
        assert_eq!(value.pointer("/correct_option_id"), Some(&Value::Null));

        let options = value
            .pointer("/options")
            .and_then(Value::as_array)
            .expect("options");
        assert_eq!(options.len(), 3);
        assert_eq!(options[0].pointer("/text"), Some(&json!("Yes")));
        assert_eq!(options[0].pointer("/voter_count"), Some(&json!(0)));
        // The numbered option bytes, URL-safe base64 without padding.
        assert_eq!(options[0].pointer("/data"), Some(&json!("AA")));
        assert_eq!(options[1].pointer("/data"), Some(&json!("AQ")));
        assert_eq!(options[2].pointer("/data"), Some(&json!("Ag")));

        // A regular poll carries no explanation.
        assert_eq!(value.pointer("/explanation"), Some(&Value::Null));
        assert_eq!(value.pointer("/explanation_entities"), Some(&Value::Null));
    }

    /// The vote state rides in the media's `PollResults`: per-option counts
    /// aligned by index, the chosen and the correct answer both reported
    /// as 0-based ids, and the quiz explanation with its entities.
    #[test]
    fn poll_media_json_reports_votes_and_the_quiz_fields() {
        let mut media = tl_poll_media(true);
        let tl::enums::PollResults::Results(results) = &mut media.results else {
            unreachable!()
        };
        results.results = Some(vec![
            tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
                chosen: false,
                correct: false,
                option: vec![0],
                voters: Some(3),
                recent_voters: None,
            }),
            tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
                chosen: true,
                correct: true,
                option: vec![1],
                voters: Some(2),
                recent_voters: None,
            }),
        ]);
        results.total_voters = Some(5);

        let value = poll_media_json(&media);
        assert_eq!(value.pointer("/type"), Some(&json!("quiz")));
        assert_eq!(value.pointer("/total_voter_count"), Some(&json!(5)));
        assert_eq!(value.pointer("/chosen_option_id"), Some(&json!(1)));
        assert_eq!(value.pointer("/correct_option_id"), Some(&json!(1)));
        let options = value
            .pointer("/options")
            .and_then(Value::as_array)
            .expect("options");
        assert_eq!(options[0].pointer("/voter_count"), Some(&json!(3)));
        assert_eq!(options[1].pointer("/voter_count"), Some(&json!(2)));
        // An option with no reported result counts zero votes.
        assert_eq!(options[2].pointer("/voter_count"), Some(&json!(0)));

        assert_eq!(value.pointer("/explanation"), Some(&json!("Nope")));
        assert_eq!(
            value.pointer("/explanation_entities/0/type"),
            Some(&json!("bold"))
        );
    }

    /// A poll message follows the media contract: the kind is `poll`, the
    /// object sits in `poll`, and the empty wire text stays no caption.
    #[test]
    fn raw_message_json_routes_poll_media() {
        let mut message = tl_message(
            5,
            "",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Poll(Box::new(tl_poll_media(
            false,
        ))));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("poll")));
        assert_eq!(
            value.pointer("/poll/question"),
            Some(&json!("Is this a poll question?"))
        );
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&Value::Null));
        // The per-kind nulls keep the message field set uniform.
        assert_eq!(value.pointer("/photo"), Some(&Value::Null));
    }

    // -- document media tier --------------------------------------------------

    /// A raw TL document with the given attributes.
    fn tl_document(attributes: Vec<tl::enums::DocumentAttribute>) -> tl::enums::MessageMedia {
        tl::enums::MessageMedia::Document(tl::types::MessageMediaDocument {
            nopremium: false,
            spoiler: false,
            video: false,
            round: false,
            voice: false,
            document: Some(tl::enums::Document::Document(tl::types::Document {
                id: 5253894098511084693,
                access_hash: -7539493366264245473,
                file_reference: b"reference".to_vec(),
                date: 60,
                mime_type: "video/mp4".to_string(),
                size: 4200,
                thumbs: None,
                video_thumbs: None,
                dc_id: 2,
                attributes,
            })),
            alt_documents: None,
            video_cover: None,
            video_timestamp: None,
            ttl_seconds: None,
        })
    }

    fn video_attribute() -> tl::enums::DocumentAttribute {
        tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
            round_message: false,
            supports_streaming: true,
            nosound: false,
            duration: 61.0,
            w: 1280,
            h: 720,
            preload_prefix_size: None,
            video_start_ts: None,
            video_codec: None,
        })
    }

    /// Videos classify by their Video attribute (round video becomes a
    /// VideoNote), with the packed VIDEO file_id Pyrogram's `Video` would
    /// expose and the wire's dimensions/duration.
    #[test]
    fn document_media_json_classifies_videos() {
        let media = tl_document(vec![
            video_attribute(),
            tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
                file_name: "clip.mp4".to_string(),
            }),
        ]);
        let mut message = tl_message(
            5,
            "a clip",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);

        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("video")));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("a clip")));
        assert_eq!(value.pointer("/video/duration"), Some(&json!(61)));
        assert_eq!(value.pointer("/video/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/video/height"), Some(&json!(720)));
        assert_eq!(
            value.pointer("/video/supports_streaming"),
            Some(&json!(true))
        );
        assert_eq!(value.pointer("/video/file_name"), Some(&json!("clip.mp4")));
        assert_eq!(value.pointer("/video/file_size"), Some(&json!(4200)));
        // The golden packer pins this exact string (verified against real
        // Pyrogram 2.0.106's `FileId.encode`).
        assert_eq!(
            value.pointer("/video/file_id").and_then(Value::as_str),
            Some("BAACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpceBA")
        );
        // Round video is a VideoNote (`length` is the square side).
        let round = tl::types::DocumentAttributeVideo {
            round_message: true,
            ..match video_attribute() {
                tl::enums::DocumentAttribute::Video(v) => v.clone(),
                _ => unreachable!(),
            }
        };
        let media = tl_document(vec![tl::enums::DocumentAttribute::Video(round)]);
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("video_note")));
        assert_eq!(value.pointer("/video_note/length"), Some(&json!(1280)));
    }

    /// An `Animated` attribute wins over the Video one (Pyrogram's GIF
    /// rule): the object is an Animation with the video's dimensions.
    #[test]
    fn document_media_json_classifies_animations() {
        let media = tl_document(vec![
            video_attribute(),
            tl::enums::DocumentAttribute::Animated,
        ]);
        let mut message = tl_message(
            5,
            "a gif",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);

        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("animation")));
        assert_eq!(value.pointer("/animation/duration"), Some(&json!(61)));
        assert_eq!(value.pointer("/animation/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/video"), Some(&Value::Null));
    }

    /// Video stickers carry no ImageSize attribute: their size comes from
    /// the Video attribute, and an empty `alt` is no emoji.
    #[test]
    fn document_media_json_sizes_video_stickers() {
        let media = tl_document(vec![
            video_attribute(),
            tl::enums::DocumentAttribute::Sticker(tl::types::DocumentAttributeSticker {
                mask: false,
                alt: String::new(),
                stickerset: tl::enums::InputStickerSet::Empty,
                mask_coords: None,
            }),
        ]);
        let tl::enums::MessageMedia::Document(document) = &media else {
            unreachable!()
        };
        let (kind, value) = document_media_json(document).expect("a document");
        assert_eq!(kind, "sticker");
        assert_eq!(value.pointer("/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/emoji"), Some(&Value::Null));

        let plain = tl_document(vec![tl::enums::DocumentAttribute::Sticker(
            tl::types::DocumentAttributeSticker {
                mask: false,
                alt: "🙂".into(),
                stickerset: tl::enums::InputStickerSet::Empty,
                mask_coords: None,
            },
        )]);
        let tl::enums::MessageMedia::Document(document) = &plain else {
            unreachable!()
        };
        let (_, value) = document_media_json(document).expect("a document");
        assert_eq!(value.pointer("/width"), Some(&json!(512)));
        assert_eq!(value.pointer("/emoji"), Some(&json!("🙂")));
    }

    /// Audio attributes split voice notes from audio files, exactly
    /// Pyrogram's pair of types.
    #[test]
    fn document_media_json_classifies_audio_and_voice() {
        let audio = tl_document(vec![
            tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
                voice: false,
                duration: 213,
                title: Some("Track".to_string()),
                performer: Some("Artist".to_string()),
                waveform: None,
            }),
            tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
                file_name: "track.mp3".to_string(),
            }),
        ]);
        let mut message = tl_message(
            5,
            "listen",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(audio);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("audio")));
        assert_eq!(value.pointer("/audio/duration"), Some(&json!(213)));
        assert_eq!(value.pointer("/audio/title"), Some(&json!("Track")));
        assert_eq!(value.pointer("/audio/performer"), Some(&json!("Artist")));
        assert_eq!(value.pointer("/audio/file_name"), Some(&json!("track.mp3")));

        let voice = tl_document(vec![tl::enums::DocumentAttribute::Audio(
            tl::types::DocumentAttributeAudio {
                voice: true,
                duration: 7,
                title: None,
                performer: None,
                waveform: Some(vec![1, 2, 3, 4]),
            },
        )]);
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(voice);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("voice")));
        assert_eq!(value.pointer("/voice/duration"), Some(&json!(7)));
        // voice notes carry no filename attribute in Pyrogram's type
        assert_eq!(value.pointer("/voice/file_name"), Some(&Value::Null));
        assert_eq!(
            value.pointer("/voice/waveform").and_then(Value::as_str),
            Some("AQIDBA")
        );
    }

    /// A document with no recognizable attribute is a plain Document, and
    /// every unclassified media stays Pyrogram's unknown-media flag.
    #[test]
    fn document_media_json_classifies_plain_documents() {
        let media = tl_document(vec![tl::enums::DocumentAttribute::Filename(
            tl::types::DocumentAttributeFilename {
                file_name: "report.pdf".to_string(),
            },
        )]);
        let mut message = tl_message(
            5,
            "here",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);

        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("document")));
        assert_eq!(
            value.pointer("/document/file_name"),
            Some(&json!("report.pdf"))
        );
        assert_eq!(
            value.pointer("/document/mime_type"),
            Some(&json!("video/mp4"))
        );

        // Unknown media: no media at all, like Pyrogram.
        let mut message = tl_message(
            5,
            "a thing",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Unsupported);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!(false)));
        assert_eq!(value.pointer("/text"), Some(&json!("a thing")));
        assert_eq!(value.pointer("/document"), Some(&Value::Null));
    }

    /// The message's entity list maps onto Pyrogram's `MessageEntityType`
    /// values, extras included (url, language).
    #[test]
    fn entities_value_maps_the_types() {
        let entities = vec![
            tl::enums::MessageEntity::Bold(tl::types::MessageEntityBold {
                offset: 0,
                length: 4,
            }),
            tl::enums::MessageEntity::Pre(tl::types::MessageEntityPre {
                offset: 5,
                length: 3,
                language: "python".to_string(),
            }),
            tl::enums::MessageEntity::TextUrl(tl::types::MessageEntityTextUrl {
                offset: 9,
                length: 4,
                url: "https://example.com".to_string(),
            }),
        ];
        let value = entities_value(Some(&entities));
        let list = value.as_array().expect("entities");
        assert_eq!(list[0].pointer("/type"), Some(&json!("bold")));
        assert_eq!(list[1].pointer("/language"), Some(&json!("python")));
        assert_eq!(list[2].pointer("/url"), Some(&json!("https://example.com")));
        // no entities at all -> null (the schema's None)
        assert_eq!(entities_value(None), Value::Null);
    }

    /// The send echo of a photo: the caption lands in `caption`, `media`
    /// is the photo kind and the photo object is built from the wire.
    #[test]
    fn raw_message_json_parses_photo_media() {
        let mut message = tl_message(
            5,
            "a caption",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Photo(tl_photo_media()));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("photo")));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
        assert_eq!(value.pointer("/photo/width"), Some(&json!(1280)));
        assert_eq!(
            value.pointer("/photo/file_id").and_then(Value::as_str),
            Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
        );
    }

    /// The private-chat short echo of a photo send carries the media photo:
    /// same routing as every other photo message.
    #[test]
    fn short_sent_message_json_parses_photo_media() {
        let short = tl::types::UpdateShortSentMessage {
            out: true,
            id: 12,
            pts: 1,
            pts_count: 1,
            date: 60,
            media: Some(tl::enums::MessageMedia::Photo(tl_photo_media())),
            entities: None,
            ttl_period: None,
        };
        let value = short_sent_message_json(&short, 42, "a caption", Some(3));
        assert_eq!(value.pointer("/media"), Some(&json!("photo")));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
        assert_eq!(value.pointer("/photo/file_size"), Some(&json!(8400)));
    }

    /// The never-observed no-echo fallback of a photo send keeps the photo
    /// media kind and the caption routing.
    #[test]
    fn sent_message_json_photo_fallback_keeps_the_return_contract() {
        let value = sent_message_json(
            &tl::enums::Updates::TooLong,
            42,
            "v3",
            None,
            7,
            Some(MEDIA_KIND_PHOTO),
        );
        assert_eq!(value.pointer("/id"), Some(&json!(0)));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("v3")));
        assert_eq!(value.pointer("/media"), Some(&json!("photo")));
        assert_eq!(value.pointer("/photo"), Some(&Value::Null));
    }

    /// The geo/contact tier routes exactly like Pyrogram's `Message._parse`:
    /// a location carries its coordinates (an empty geo point keeps the kind
    /// but no object), a venue nests the location, a contact collapses the
    /// empty optionals, and a dice carries the emoticon and its value. The
    /// wire text becomes the caption of every one of them.
    #[test]
    fn geo_contact_dice_media_route_like_pyrogram() {
        let point = tl::enums::GeoPoint::Point(tl::types::GeoPoint {
            long: -46.65,
            lat: -23.55,
            access_hash: 0,
            accuracy_radius: None,
        });
        let mut message = tl_message(
            5,
            "meet me there",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );

        let media = tl::enums::MessageMedia::Geo(tl::types::MessageMediaGeo { geo: point.clone() });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("location")));
        assert_eq!(value.pointer("/text"), Some(&Value::Null));
        assert_eq!(value.pointer("/caption"), Some(&json!("meet me there")));
        assert_eq!(value.pointer("/location/longitude"), Some(&json!(-46.65)));
        assert_eq!(value.pointer("/location/latitude"), Some(&json!(-23.55)));

        // An empty point: still location media, no typed object.
        let media = tl::enums::MessageMedia::Geo(tl::types::MessageMediaGeo {
            geo: tl::enums::GeoPoint::Empty,
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("location")));
        assert_eq!(value.pointer("/location"), Some(&Value::Null));

        let media = tl::enums::MessageMedia::Venue(tl::types::MessageMediaVenue {
            geo: point,
            title: "Parks".to_string(),
            address: "Downtown".to_string(),
            provider: "foursquare".to_string(),
            venue_id: "4bf58dd8d48988d1e094173d".to_string(),
            venue_type: "arts_entertainment/default".to_string(),
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("venue")));
        assert_eq!(value.pointer("/venue/title"), Some(&json!("Parks")));
        assert_eq!(value.pointer("/venue/address"), Some(&json!("Downtown")));
        assert_eq!(
            value
                .pointer("/venue/foursquare_id")
                .and_then(Value::as_str),
            Some("4bf58dd8d48988d1e094173d")
        );
        assert_eq!(
            value.pointer("/venue/foursquare_type"),
            Some(&json!("arts_entertainment/default"))
        );
        assert_eq!(
            value.pointer("/venue/location/latitude"),
            Some(&json!(-23.55))
        );

        // An empty foursquare id collapses to null, the type rides verbatim.
        let media = tl::enums::MessageMedia::Venue(tl::types::MessageMediaVenue {
            geo: tl::enums::GeoPoint::Empty,
            title: "Somewhere".to_string(),
            address: "Nowhere".to_string(),
            provider: "foursquare".to_string(),
            venue_id: String::new(),
            venue_type: String::new(),
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/venue/foursquare_id"), Some(&Value::Null));
        assert_eq!(value.pointer("/venue/foursquare_type"), Some(&json!("")));

        let media = tl::enums::MessageMedia::Contact(tl::types::MessageMediaContact {
            phone_number: "+1-123-456-7890".to_string(),
            first_name: "Name".to_string(),
            last_name: String::new(),
            vcard: String::new(),
            user_id: 42,
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("contact")));
        assert_eq!(
            value.pointer("/contact/phone_number"),
            Some(&json!("+1-123-456-7890"))
        );
        assert_eq!(value.pointer("/contact/first_name"), Some(&json!("Name")));
        assert_eq!(value.pointer("/contact/last_name"), Some(&Value::Null));
        assert_eq!(value.pointer("/contact/vcard"), Some(&Value::Null));
        assert_eq!(value.pointer("/contact/user_id"), Some(&json!(42)));

        // The zero user id of an unregistered contact collapses to null.
        let media = tl::enums::MessageMedia::Contact(tl::types::MessageMediaContact {
            phone_number: "+1-123-456-7890".to_string(),
            first_name: "Name".to_string(),
            last_name: "McName".to_string(),
            vcard: "BEGIN:VCARD\nEND:VCARD".to_string(),
            user_id: 0,
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/contact/user_id"), Some(&Value::Null));
        assert_eq!(value.pointer("/contact/last_name"), Some(&json!("McName")));

        let media = tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
            value: 4,
            emoticon: "🎲".to_string(),
            game_outcome: None,
        });
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(media);
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("dice")));
        assert_eq!(value.pointer("/dice/emoji"), Some(&json!("🎲")));
        assert_eq!(value.pointer("/dice/value"), Some(&json!(4)));
        // the per-kind nulls keep the message field set uniform
        assert_eq!(value.pointer("/location"), Some(&Value::Null));
    }

    /// A `messageMediaGame` as schema `game` — Pyrogram's `Game._parse`
    /// fields: the identity and texts, the cover photo as the same `Photo`
    /// the message-photo tier builds, and the game's MP4 as an `Animation`
    /// when the game carries one.
    #[test]
    fn game_media_json_builds_the_pyrogram_game() {
        let photo = match tl_photo_media().photo {
            Some(tl::enums::Photo::Photo(p)) => p,
            _ => unreachable!("the test photo carries one"),
        };
        let document = tl::types::Document {
            id: 5253894098511084693,
            access_hash: -7539493366264245473,
            file_reference: b"reference".to_vec(),
            date: 60,
            mime_type: "video/mp4".to_string(),
            size: 4200,
            thumbs: None,
            video_thumbs: None,
            dc_id: 2,
            attributes: vec![
                video_attribute(),
                tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
                    file_name: "game.mp4".to_string(),
                }),
            ],
        };
        let media = tl::types::MessageMediaGame {
            game: tl::enums::Game::Game(tl::types::Game {
                id: 77,
                access_hash: 78,
                short_name: "mygame".to_string(),
                title: "The Game".to_string(),
                description: "play it".to_string(),
                photo: tl::enums::Photo::Photo(photo),
                document: Some(tl::enums::Document::Document(document)),
            }),
        };

        let mut message = tl_message(
            5,
            "",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Game(media));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/media"), Some(&json!("game")));
        assert_eq!(value.pointer("/game/id"), Some(&json!(77)));
        assert_eq!(value.pointer("/game/title"), Some(&json!("The Game")));
        assert_eq!(value.pointer("/game/short_name"), Some(&json!("mygame")));
        assert_eq!(value.pointer("/game/description"), Some(&json!("play it")));
        // the cover photo: the same packed file_id the message-photo tier
        // builds over the same raw photo
        assert_eq!(
            value.pointer("/game/photo/file_id").and_then(Value::as_str),
            Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
        );
        assert_eq!(value.pointer("/game/photo/width"), Some(&json!(1280)));
        // the game's MP4: an Animation with the video attribute's dimensions
        assert_eq!(value.pointer("/game/animation/duration"), Some(&json!(61)));
        assert_eq!(value.pointer("/game/animation/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/game/animation/height"), Some(&json!(720)));
        assert_eq!(
            value.pointer("/game/animation/file_name"),
            Some(&json!("game.mp4"))
        );
        assert_eq!(
            value
                .pointer("/game/animation/file_id")
                .and_then(Value::as_str),
            Some("CgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpceBA")
        );

        // A game without the animation document keeps it null.
        let media = tl::types::MessageMediaGame {
            game: tl::enums::Game::Game(tl::types::Game {
                id: 77,
                access_hash: 78,
                short_name: "mygame".to_string(),
                title: "The Game".to_string(),
                description: "play it".to_string(),
                photo: tl::enums::Photo::Empty(tl::types::PhotoEmpty { id: 5 }),
                document: None,
            }),
        };
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.media = Some(tl::enums::MessageMedia::Game(media));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/game/photo"), Some(&Value::Null));
        assert_eq!(value.pointer("/game/animation"), Some(&Value::Null));
    }

    fn tl_dialog(peer: tl::enums::Peer, unread: i32) -> tl::types::Dialog {
        tl::types::Dialog {
            pinned: false,
            unread_mark: true,
            view_forum_as_messages: false,
            peer,
            top_message: 0,
            read_inbox_max_id: 0,
            read_outbox_max_id: 0,
            unread_count: unread,
            unread_mentions_count: 2,
            unread_reactions_count: 0,
            unread_poll_votes_count: 0,
            notify_settings: tl::enums::PeerNotifySettings::Settings(
                tl::types::PeerNotifySettings {
                    show_previews: None,
                    silent: None,
                    mute_until: None,
                    ios_sound: None,
                    android_sound: None,
                    other_sound: None,
                    stories_muted: None,
                    stories_hide_sender: None,
                    stories_ios_sound: None,
                    stories_android_sound: None,
                    stories_other_sound: None,
                },
            ),
            pts: None,
            draft: None,
            folder_id: None,
            ttl_period: None,
        }
    }

    /// Pyrogram's `Dialog._parse` mapping: the conversation from the
    /// reply's peer lists (typed, marked id) paired with its top message
    /// — keyed by the dialog's peer, `messageEmpty` skipped — and the
    /// unread counters riding the dialog itself.
    #[test]
    fn dialog_json_pairs_the_top_message_by_peer() {
        let peer = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 });
        let value = dialog_json(
            &tl_dialog(peer, 12),
            &[
                tl_message(
                    9,
                    "top of a private chat",
                    tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                    None,
                    false,
                ),
                tl::enums::Message::Empty(tl::types::MessageEmpty {
                    peer_id: None,
                    id: 8,
                }),
                tl_message(
                    5,
                    "top of the channel",
                    tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
                    None,
                    true,
                ),
            ],
            &[raw_user(None)],
            &[tl_channel(7, "Team", true)],
        );
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
        assert_eq!(value.pointer("/top_message/id"), Some(&json!(5)));
        assert_eq!(
            value.pointer("/top_message/text"),
            Some(&json!("top of the channel"))
        );
        assert_eq!(value.pointer("/unread_messages_count"), Some(&json!(12)));
        assert_eq!(value.pointer("/unread_mentions_count"), Some(&json!(2)));
        assert_eq!(value.pointer("/unread_mark"), Some(&json!(true)));
        assert_eq!(value.pointer("/is_pinned"), Some(&json!(false)));
    }

    /// A dialog whose top message the envelope does not carry — `messageEmpty`
    /// only, or no message at all — parses with a `null` top message, like
    /// Pyrogram's `messages.get(...)` miss.
    #[test]
    fn dialog_json_top_message_is_null_when_the_envelope_lacks_it() {
        let peer = tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 });
        let with_empty = dialog_json(
            &tl_dialog(peer.clone(), 1),
            &[tl::enums::Message::Empty(tl::types::MessageEmpty {
                peer_id: None,
                id: 8,
            })],
            &[raw_user(None)],
            &[],
        );
        assert_eq!(with_empty.pointer("/top_message"), Some(&Value::Null));
        assert_eq!(with_empty.pointer("/chat/type"), Some(&json!("private")));

        let with_none = dialog_json(&tl_dialog(peer, 1), &[], &[raw_user(None)], &[]);
        assert_eq!(with_none.pointer("/top_message"), Some(&Value::Null));
    }

    fn banned_rights(denied: &[&str]) -> tl::enums::ChatBannedRights {
        let d = |name: &str| denied.contains(&name);
        tl::enums::ChatBannedRights::Rights(tl::types::ChatBannedRights {
            view_messages: false,
            send_messages: d("send_messages"),
            send_media: false,
            send_stickers: d("send_stickers"),
            send_gifs: d("send_gifs"),
            send_games: d("send_games"),
            send_inline: d("send_inline"),
            embed_links: false,
            send_polls: false,
            change_info: false,
            invite_users: false,
            pin_messages: false,
            manage_topics: false,
            send_photos: false,
            send_videos: false,
            send_roundvideos: false,
            send_audios: false,
            send_voices: false,
            send_docs: false,
            send_plain: false,
            edit_rank: false,
            send_reactions: false,
            until_date: 0,
        })
    }

    /// `can_send_other_messages` is allowed while any of the four "other"
    /// kinds is, like Pyrogram's `ChatPermissions._parse`.
    #[test]
    fn banned_rights_json_follows_pyrogram_permissions() {
        let other = |denied: &[&str]| {
            banned_rights_json(&banned_rights(denied))["can_send_other_messages"].clone()
        };
        assert_eq!(other(&[]), json!(true));
        assert_eq!(other(&["send_stickers"]), json!(true));
        assert_eq!(
            other(&["send_stickers", "send_gifs", "send_games", "send_inline"]),
            json!(false)
        );
        let value = banned_rights_json(&banned_rights(&["send_messages"]));
        assert_eq!(value["can_send_messages"], json!(false));
        assert_eq!(value["can_send_polls"], json!(true));
    }

    #[test]
    fn admin_rights_json_maps_other_to_can_manage_chat() {
        let rights = tl::enums::ChatAdminRights::Rights(tl::types::ChatAdminRights {
            change_info: false,
            post_messages: false,
            edit_messages: false,
            delete_messages: true,
            ban_users: false,
            invite_users: false,
            pin_messages: false,
            add_admins: false,
            anonymous: false,
            manage_call: false,
            other: true,
            manage_topics: false,
            post_stories: false,
            edit_stories: false,
            delete_stories: false,
            manage_direct_messages: false,
            manage_ranks: false,
        });
        let value = admin_rights_json(&rights);
        assert_eq!(value["can_manage_chat"], json!(true));
        assert_eq!(value["can_delete_messages"], json!(true));
        assert_eq!(value["can_change_info"], json!(false));
    }

    /// Inline message ids use the Bot API's packed string form.
    #[test]
    fn pack_inline_message_id_matches_the_bot_api_format() {
        let id = tl::enums::InputBotInlineMessageId::Id(tl::types::InputBotInlineMessageId {
            dc_id: 2,
            id: 123456789,
            access_hash: -42,
        });
        assert_eq!(pack_inline_message_id(&id), "AgAAABXNWwcAAAAA1v________8");
        let id64 = tl::enums::InputBotInlineMessageId::Id64(tl::types::InputBotInlineMessageId64 {
            dc_id: 4,
            owner_id: 777,
            id: 55,
            access_hash: -9,
        });
        assert_eq!(
            pack_inline_message_id(&id64),
            "BAAAAAkDAAAAAAAANwAAAPf_________"
        );
    }

    /// Forward headers, via-bot and grouping fields reach the schema, users
    /// from the envelope when it has them and by id otherwise.
    #[test]
    fn raw_message_json_carries_forward_and_via_fields() {
        let mut message = tl_message(
            5,
            "fwd",
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            false,
        );
        let tl::enums::Message::Message(m) = &mut message else {
            unreachable!()
        };
        m.via_bot_id = Some(77);
        m.grouped_id = Some(123);
        m.fwd_from = Some(tl::enums::MessageFwdHeader::Header(
            tl::types::MessageFwdHeader {
                imported: false,
                saved_out: false,
                from_id: Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
                    channel_id: 9,
                })),
                from_name: None,
                date: 50,
                channel_post: Some(11),
                post_author: Some("ed".into()),
                saved_from_peer: None,
                saved_from_msg_id: None,
                saved_from_id: None,
                saved_from_name: None,
                saved_date: None,
                psa_type: None,
            },
        ));
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value.pointer("/via_bot/id"), Some(&json!(77)));
        assert_eq!(value.pointer("/media_group_id"), Some(&json!("123")));
        assert_eq!(value.pointer("/forward_date"), Some(&json!(50)));
        assert_eq!(
            value.pointer("/forward_from_chat/type"),
            Some(&json!("channel"))
        );
        assert_eq!(value.pointer("/forward_from_message_id"), Some(&json!(11)));
        assert_eq!(value.pointer("/forward_signature"), Some(&json!("ed")));
        assert_eq!(value.pointer("/service"), Some(&Value::Null));
    }
}
