//! Pure translation from grammers/TL types to schema JSON, unit-testable
//! without a Telegram connection.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_client::update::{CallbackQuery, InlineQuery, Update};
use grammers_session::types::PeerId;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::{json, Value};

use crate::file_id::{
    b64_urlsafe_encode, pack_document_file_id, pack_document_unique_id, pack_photo_file_id,
    pack_thumbnail_file_id, FILE_TYPE_ANIMATION, FILE_TYPE_AUDIO, FILE_TYPE_DOCUMENT,
    FILE_TYPE_STICKER, FILE_TYPE_THUMBNAIL, FILE_TYPE_VIDEO, FILE_TYPE_VIDEO_NOTE, FILE_TYPE_VOICE,
};

mod admin_log;
mod forum;
mod invites;
mod profile;
mod reactions;
mod shared_peers;
mod stories;
mod updates;

pub(crate) use admin_log::chat_event_json;
pub(crate) use forum::forum_topics_page_json;
pub(crate) use profile::emoji_status_json;
pub(crate) use reactions::chat_reactions_json;
pub(crate) use stories::{
    all_stories_json, found_stories_json, peer_stories_json, report_result_json, stories_page_json,
    stories_views_json, story_album_json, story_albums_json, story_reactions_page_json,
    story_views_page_json, updates_stealth_mode_json, updates_story_json,
};
use updates::user_status_fields;

pub(crate) use invites::{
    admin_with_invites_json, chat_joiner_json, exported_invite_json, invite_link_json,
};

pub(crate) const SCHEMA_VERSION: i32 = 1;

// `Message.media` values (Pyrogram's `MessageMediaType`). Live locations
// (`messageMediaGeoLive`) are left unparsed, as in Pyrogram.
pub(crate) const MEDIA_KIND_PHOTO: &str = "photo";
pub(crate) const MEDIA_KIND_WEB_PAGE: &str = "web_page";
pub(crate) const MEDIA_KIND_VIDEO: &str = "video";
pub(crate) const MEDIA_KIND_VOICE: &str = "voice";
pub(crate) const MEDIA_KIND_AUDIO: &str = "audio";
pub(crate) const MEDIA_KIND_ANIMATION: &str = "animation";
pub(crate) const MEDIA_KIND_DOCUMENT: &str = "document";
pub(crate) const MEDIA_KIND_STICKER: &str = "sticker";
pub(crate) const MEDIA_KIND_VIDEO_NOTE: &str = "video_note";
pub(crate) const MEDIA_KIND_POLL: &str = "poll";
pub(crate) const MEDIA_KIND_LOCATION: &str = "location";
pub(crate) const MEDIA_KIND_VENUE: &str = "venue";
pub(crate) const MEDIA_KIND_CONTACT: &str = "contact";
pub(crate) const MEDIA_KIND_DICE: &str = "dice";
pub(crate) const MEDIA_KIND_GAME: &str = "game";
/// Past Pyrogram 2.0.106: a story shared in a chat.
pub(crate) const MEDIA_KIND_STORY: &str = "story";

// `Poll.type` values (Pyrogram's `PollType`).
const POLL_TYPE_QUIZ: &str = "quiz";
const POLL_TYPE_REGULAR: &str = "regular";

// Pyrogram's `ChatMemberStatus` values.
const MEMBER_STATUS_OWNER: &str = "owner";
const MEMBER_STATUS_ADMIN: &str = "administrator";
const MEMBER_STATUS_MEMBER: &str = "member";
const MEMBER_STATUS_RESTRICTED: &str = "restricted";
const MEMBER_STATUS_LEFT: &str = "left";
const MEMBER_STATUS_BANNED: &str = "banned";

fn versioned(mut v: Value) -> Value {
    if let Value::Object(map) = &mut v {
        map.insert("v".into(), json!(SCHEMA_VERSION));
    }
    v
}

/// Convert a schema `Value` tree to Python objects (used by `next_update`
/// to skip a JSON round trip).
pub(crate) fn value_to_pyobject(py: Python<'_>, value: &Value) -> PyResult<Py<PyAny>> {
    use pyo3::conversion::IntoPyObjectExt;

    match value {
        Value::Null => Ok(py.None()),
        Value::Bool(b) => b.into_py_any(py),
        Value::Number(number) => match (number.as_i64(), number.as_u64()) {
            (Some(int), _) => int.into_py_any(py),
            (_, Some(uint)) => uint.into_py_any(py),
            _ => number.as_f64().unwrap_or_default().into_py_any(py),
        },
        Value::String(text) => text.into_py_any(py),
        Value::Array(items) => {
            let entries = items
                .iter()
                .map(|item| value_to_pyobject(py, item))
                .collect::<PyResult<Vec<_>>>()?;
            pyo3::types::PyList::new(py, entries)?.into_py_any(py)
        }
        Value::Object(map) => {
            let dict = pyo3::types::PyDict::new(py);
            for (key, item) in map {
                dict.set_item(key, value_to_pyobject(py, item)?)?;
            }
            dict.into_py_any(py)
        }
    }
}

/// A `Peer::User` as schema `user`.
pub(crate) fn user_json(user: &User) -> Value {
    raw_user_json(&user.raw)
}

/// Any `Peer` as schema `chat` (pyrogram `ChatType` values).
pub(crate) fn peer_json(peer: &Peer) -> Value {
    match peer {
        Peer::User(user) => raw_user_chat_json(&user.raw),
        Peer::Group(group) => raw_chat_json(&group.raw),
        Peer::Channel(channel) => raw_chat_json(&tl::enums::Chat::Channel(channel.raw.clone())),
        Peer::Community(community) => {
            raw_chat_json(&tl::enums::Chat::Community(community.raw.clone()))
        }
    }
}

/// A document and the attributes the per-kind builders read.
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

/// A document's `thumbs` as Pyrogram's `Thumbnail._parse` builds them:
/// every plain size, unsorted, each with its own THUMBNAIL `file_id`.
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

/// The fields every document-derived type shares.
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

/// A `messageMediaDocument` as `(media kind, object)`, classified in
/// Pyrogram's order: `Animated` attribute (even alongside a Video one),
/// Sticker, Video (round: VideoNote), Audio (voice: Voice), else Document.
/// `None` when the media carries no document.
fn document_media_json(media: &tl::types::MessageMediaDocument) -> Option<(&'static str, Value)> {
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
        (MEDIA_KIND_STICKER, sticker_json(doc, &parts, &sticker.alt))
    } else if let Some(video) = parts.video {
        if video.round_message {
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
            let mut map = document_common_json(&parts, FILE_TYPE_VOICE);
            map.insert("duration".into(), json!(audio.duration));
            map.insert(
                "waveform".into(),
                // The Python layer decodes this back to bytes.
                json!(audio.waveform.as_deref().map(b64_urlsafe_encode)),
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

/// A sticker document as schema `sticker`; `alt` is its emoji.
fn sticker_json(doc: &tl::types::Document, parts: &DocumentParts<'_>, alt: &str) -> Value {
    // Dimensions: the ImageSize attribute, else the Video one (video
    // stickers), else 512 px.
    let (w, h) = doc
        .attributes
        .iter()
        .find_map(|a| match a {
            tl::enums::DocumentAttribute::ImageSize(s) => Some((s.w, s.h)),
            _ => None,
        })
        .or(parts.video.map(|v| (v.w, v.h)))
        .unwrap_or((512, 512));
    let mut map = document_common_json(parts, FILE_TYPE_STICKER);
    map.insert("width".into(), json!(w));
    map.insert("height".into(), json!(h));
    map.insert(
        "is_animated".into(),
        json!(doc.mime_type == "application/x-tgsticker"),
    );
    map.insert("is_video".into(), json!(doc.mime_type == "video/webm"));
    map.insert("emoji".into(), json!((!alt.is_empty()).then_some(alt)));
    map.insert("thumbs".into(), document_thumbs_json(parts));
    // The set: its short name when the document carries it, else the id
    // and access hash Python resolves it from (`get_sticker_set_name`).
    let set = doc.attributes.iter().find_map(|a| match a {
        tl::enums::DocumentAttribute::Sticker(sticker) => Some(&sticker.stickerset),
        tl::enums::DocumentAttribute::CustomEmoji(emoji) => Some(&emoji.stickerset),
        _ => None,
    });
    match set {
        Some(tl::enums::InputStickerSet::ShortName(set)) => {
            map.insert("set_name".into(), json!(set.short_name));
        }
        Some(tl::enums::InputStickerSet::Id(set)) => {
            map.insert("set_id".into(), json!([set.id, set.access_hash]));
        }
        _ => {}
    }
    Value::Object(map)
}

/// A custom emoji document as schema `sticker`, its emoji from the custom
/// emoji attribute.
pub(crate) fn custom_emoji_sticker_json(document: &tl::enums::Document) -> Option<Value> {
    let tl::enums::Document::Document(doc) = document else {
        return None;
    };
    let alt = doc
        .attributes
        .iter()
        .find_map(|a| match a {
            tl::enums::DocumentAttribute::CustomEmoji(emoji) => Some(emoji.alt.as_str()),
            tl::enums::DocumentAttribute::Sticker(sticker) => Some(sticker.alt.as_str()),
            _ => None,
        })
        .unwrap_or("");
    Some(sticker_json(doc, &document_parts(doc), alt))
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

/// A bare document as the schema object of the kind it classifies as
/// (audio, video, animation, ...), or `None` for an empty one.
pub(crate) fn document_json(document: &tl::enums::Document) -> Option<Value> {
    let media = tl::types::MessageMediaDocument {
        nopremium: false,
        spoiler: false,
        video: false,
        round: false,
        voice: false,
        document: Some(document.clone()),
        alt_documents: None,
        video_cover: None,
        video_timestamp: None,
        ttl_seconds: None,
    };
    document_media_json(&media).map(|(_, value)| value)
}

/// A link preview as schema `web_page`: Pyrogram's `WebPage` scalars.
fn web_page_json(page: &tl::types::WebPage) -> Value {
    let mut value = versioned(json!({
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
    }));
    if let Some(tl::enums::Photo::Photo(photo)) = &page.photo {
        value["photo"] = json!(photo_json_from_photo(photo, None));
    }
    // The page's document as Pyrogram files it: audio (voice included),
    // animation, video (round included) or a plain document.
    if let Some(document) = &page.document {
        let media = tl::types::MessageMediaDocument {
            nopremium: false,
            spoiler: false,
            video: false,
            round: false,
            voice: false,
            document: Some(document.clone()),
            alt_documents: None,
            video_cover: None,
            video_timestamp: None,
            ttl_seconds: None,
        };
        if let Some((kind, media)) = document_media_json(&media) {
            let key = match kind {
                MEDIA_KIND_AUDIO | MEDIA_KIND_VOICE => "audio",
                MEDIA_KIND_ANIMATION => "animation",
                MEDIA_KIND_VIDEO | MEDIA_KIND_VIDEO_NOTE => "video",
                _ => "document",
            };
            value[key] = media;
        }
    }
    value
}

/// How a message's link preview was built, as schema
/// `link_preview_options` (the Bot API's `LinkPreviewOptions`).
fn link_preview_options_json(media: &tl::types::MessageMediaWebPage, invert_media: bool) -> Value {
    let url = match &media.webpage {
        tl::enums::WebPage::Page(page) => Some(page.url.clone()),
        tl::enums::WebPage::Pending(page) => page.url.clone(),
        tl::enums::WebPage::Empty(page) => page.url.clone(),
        tl::enums::WebPage::NotModified(_) => None,
    };
    json!({
        "is_disabled": false,
        "url": url,
        "prefer_small_media": media.force_small_media,
        "prefer_large_media": media.force_large_media,
        "show_above_text": invert_media,
    })
}

/// Route a message body to `text` or `caption`: media messages other than
/// link previews have a caption. Empty bodies are `None`.
fn text_and_caption(media: &Value, raw_text: &str) -> (Option<String>, Option<String>) {
    let body = (!raw_text.is_empty()).then(|| raw_text.to_string());
    match media {
        Value::Bool(false) | Value::Null => (body, None),
        Value::String(kind) if kind == MEDIA_KIND_WEB_PAGE => (body, None),
        _ => (None, body),
    }
}

/// The media fields of a schema `message`: `media`, one null-or-object field
/// per kind, and `has_media_spoiler`. `media` is the kind string, `false`
/// for no (or unsupported) media, or `true` for a document without an object.
fn media_object_fields(
    media: Option<&tl::enums::MessageMedia>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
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
        MEDIA_KIND_STORY,
    ] {
        fields.insert(kind.into(), Value::Null);
    }

    let (media_kind, media_value, spoiler): (Value, Value, bool) = match media {
        None | Some(tl::enums::MessageMedia::Empty) => (json!(false), Value::Null, false),
        Some(tl::enums::MessageMedia::Photo(p)) => (
            json!(MEDIA_KIND_PHOTO),
            photo_media_json(p).unwrap_or(Value::Null),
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
            None => (json!(true), Value::Null, d.spoiler),
        },
        // A pending link preview counts as no media.
        Some(tl::enums::MessageMedia::WebPage(w)) => match &w.webpage {
            tl::enums::WebPage::Page(page) => {
                (json!(MEDIA_KIND_WEB_PAGE), web_page_json(page), false)
            }
            _ => (json!(false), Value::Null, false),
        },
        Some(tl::enums::MessageMedia::Story(story)) => (
            json!(MEDIA_KIND_STORY),
            stories::story_media_json(story, users, chats),
            false,
        ),
        // Media oxigram has no type for.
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
    let reply_rows = |rows: &[tl::enums::KeyboardButtonRow]| -> Vec<Vec<Value>> {
        rows.iter()
            .map(|tl::enums::KeyboardButtonRow::Row(row)| {
                row.buttons.iter().map(keyboard_button_json).collect()
            })
            .collect()
    };
    let inline_rows = |rows: &[tl::enums::KeyboardInlineButtonRow]| -> Vec<Vec<Value>> {
        rows.iter()
            .map(|tl::enums::KeyboardInlineButtonRow::Row(row)| {
                row.buttons.iter().map(inline_button_json).collect()
            })
            .collect()
    };
    versioned(match markup {
        tl::enums::ReplyMarkup::ReplyInlineMarkup(m) => json!({
            "type": "inline",
            "inline_keyboard": inline_rows(&m.rows),
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardMarkup(m) => json!({
            "type": "reply",
            "keyboard": reply_rows(&m.rows),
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

/// One inline keyboard button with Pyrogram's field names. Callback data
/// that is not UTF-8 travels as `callback_data_b64`.
fn inline_button_json(button: &tl::enums::KeyboardInlineButton) -> Value {
    use tl::enums::InlineButtonType as T;
    let tl::enums::KeyboardInlineButton::Button(button) = button;
    let text = &button.text;
    match &button.r#type {
        T::Callback(b) => match std::str::from_utf8(&b.data) {
            Ok(data) => json!({"text": text, "callback_data": data}),
            Err(_) => json!({
                "text": text,
                "callback_data_b64": b64_urlsafe_encode(&b.data),
            }),
        },
        T::Url(b) => json!({"text": text, "url": b.url}),
        T::UrlAuth(b) => json!({
            "text": text,
            "login_url": {"url": b.url, "forward_text": b.fwd_text, "button_id": b.button_id},
        }),
        T::UserProfile(b) => json!({"text": text, "user_id": b.user_id}),
        T::SwitchInline(b) if b.same_peer => {
            json!({"text": text, "switch_inline_query_current_chat": b.query})
        }
        // a button limited to some chats also keeps the plain query, as
        // Pyrogram read it
        T::SwitchInline(b) => match &b.peer_types {
            Some(types) => json!({
                "text": text,
                "switch_inline_query": b.query,
                "switch_inline_query_chosen_chat": chosen_chat_json(&b.query, types),
            }),
            None => json!({"text": text, "switch_inline_query": b.query}),
        },
        T::Copy(b) => json!({"text": text, "copy_text": b.copy_text}),
        T::Game => json!({"text": text, "callback_game": true}),
        T::WebView(b) => json!({"text": text, "web_app_url": b.url}),
        // Kinds Pyrogram has no field for: the text alone.
        T::InputInlineButtonTypeUrlAuth(_)
        | T::InputInlineButtonTypeUserProfile(_)
        | T::Buy
        | T::Disabled => json!({"text": text}),
    }
}

/// The chats a chosen-chat inline button lets the user pick, as the Bot
/// API's `SwitchInlineQueryChosenChat`.
fn chosen_chat_json(query: &str, types: &[tl::enums::InlineQueryPeerType]) -> Value {
    use tl::enums::InlineQueryPeerType as P;
    let has = |wanted: fn(&P) -> bool| types.iter().any(wanted);
    json!({
        "query": query,
        "allow_user_chats": has(|t| matches!(t, P::Pm | P::SameBotPm)),
        "allow_bot_chats": has(|t| matches!(t, P::BotPm)),
        "allow_group_chats": has(|t| matches!(t, P::Chat | P::Megagroup)),
        "allow_channel_chats": has(|t| matches!(t, P::Broadcast)),
    })
}

/// One reply keyboard button with Pyrogram's field names.
fn keyboard_button_json(button: &tl::enums::KeyboardButton) -> Value {
    use tl::enums::ButtonType as T;
    let tl::enums::KeyboardButton::Button(button) = button;
    let text = &button.text;
    match &button.r#type {
        T::SimpleWebView(b) => json!({"text": text, "web_app_url": b.url}),
        T::RequestPhone => json!({"text": text, "request_contact": true}),
        T::RequestGeoLocation => json!({"text": text, "request_location": true}),
        T::RequestPeer(b) => {
            match shared_peers::request_button_json(b.button_id, &b.peer_type, b.max_quantity) {
                Some((key, value)) => json!({"text": text, key: value}),
                None => json!({"text": text}),
            }
        }
        // Plain buttons, and kinds Pyrogram has no field for: the text alone.
        T::Default | T::RequestPoll(_) | T::InputButtonTypeRequestPeer(_) => {
            json!({"text": text})
        }
    }
}

/// A date entity's flags as the Bot API's `date_time_format`
/// (`r|w?[dD]?[tT]?`).
pub(crate) fn date_time_format(entity: &tl::types::MessageEntityFormattedDate) -> String {
    if entity.relative {
        return "r".into();
    }
    let mut format = String::new();
    for (set, code) in [
        (entity.day_of_week, 'w'),
        (entity.short_date, 'd'),
        (entity.long_date, 'D'),
        (entity.short_time, 't'),
        (entity.long_time, 'T'),
    ] {
        if set {
            format.push(code);
        }
    }
    format
}

/// A raw TL entity list as schema `entities` (Pyrogram's
/// `MessageEntityType` values), or `None` when the message has none.
pub(crate) fn entities_value(entities: Option<&[tl::enums::MessageEntity]>) -> Value {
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
                tl::enums::MessageEntity::Blockquote(e) if e.collapsed => {
                    ("expandable_blockquote", e.offset, e.length)
                }
                tl::enums::MessageEntity::Blockquote(e) => ("blockquote", e.offset, e.length),
                tl::enums::MessageEntity::FormattedDate(e) => ("date_time", e.offset, e.length),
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
                tl::enums::MessageEntity::FormattedDate(e) => {
                    value["unix_time"] = json!(e.date);
                    value["date_time_format"] = json!(date_time_format(e));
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

/// A raw TL photo as schema `photo`, as Pyrogram's `Photo._parse` builds it:
/// the largest size's dimensions and `file_id`, plus thumbnails. `None` when
/// no size has dimensions. Used for message photos and game covers.
pub(crate) fn photo_json_from_photo(
    photo: &tl::types::Photo,
    ttl_seconds: Option<i32>,
) -> Option<Value> {
    let size_char = |r#type: &str| r#type.chars().next().unwrap_or('x');

    // The main size is the largest; progressive sizes count at their
    // biggest part, stripped and path sizes have no dimensions.
    let mut candidates: Vec<(char, i32, i32, i32)> = Vec::new();
    // Only plain sizes become thumbnails.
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

    // Every plain size but the largest, each with its own file_id.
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

/// A `messageMediaPhoto` as schema `photo`; `None` when the photo is empty.
fn photo_media_json(media: &tl::types::MessageMediaPhoto) -> Option<Value> {
    let tl::enums::Photo::Photo(photo) = media.photo.as_ref()? else {
        return None;
    };
    photo_json_from_photo(photo, media.ttl_seconds)
}

/// A geo point as schema `location`; null when the point is empty.
fn location_media_json(geo: &tl::enums::GeoPoint) -> Value {
    match geo {
        tl::enums::GeoPoint::Point(point) => versioned(json!({
            "longitude": point.long,
            "latitude": point.lat,
        })),
        tl::enums::GeoPoint::Empty => Value::Null,
    }
}

/// A `messageMediaVenue` as schema `venue`. An empty `venue_id` becomes
/// null (`venue_type` is kept as-is, like Pyrogram).
fn venue_media_json(media: &tl::types::MessageMediaVenue) -> Value {
    versioned(json!({
        "location": location_media_json(&media.geo),
        "title": media.title,
        "address": media.address,
        "foursquare_id": (!media.venue_id.is_empty()).then(|| media.venue_id.clone()),
        "foursquare_type": media.venue_type,
    }))
}

/// A `messageMediaContact` as schema `contact`; empty strings and a zero
/// user id become null.
fn contact_media_json(media: &tl::types::MessageMediaContact) -> Value {
    versioned(json!({
        "phone_number": media.phone_number,
        "first_name": media.first_name,
        "last_name": (!media.last_name.is_empty()).then(|| media.last_name.clone()),
        "user_id": (media.user_id != 0).then_some(media.user_id),
        "vcard": (!media.vcard.is_empty()).then(|| media.vcard.clone()),
    }))
}

/// A `messageMediaDice` as schema `dice`.
fn dice_media_json(media: &tl::types::MessageMediaDice) -> Value {
    versioned(json!({
        "emoji": media.emoticon,
        "value": media.value,
    }))
}

/// A `messageMediaGame` as schema `game`, with its cover `photo` and
/// optional `animation`.
fn game_media_json(media: &tl::types::MessageMediaGame) -> Value {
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

/// A `messageMediaPoll` as schema `poll`. Question and answer texts are
/// flattened to plain strings (Pyrogram's `Poll` has no entities for them).
fn poll_media_json(media: &tl::types::MessageMediaPoll) -> Value {
    let tl::enums::Poll::Poll(poll) = &media.poll;
    let question = match &poll.question {
        tl::enums::TextWithEntities::Entities(text) => text.text.clone(),
    };
    let tl::enums::PollResults::Results(results) = &media.results;

    // Results align with answers by index; a missing one means zero votes.
    let empty = Vec::new();
    let option_results = results.results.as_deref().unwrap_or(&empty);

    let mut options = Vec::with_capacity(poll.answers.len());
    let mut chosen_option_id = Value::Null;
    let mut correct_option_id = Value::Null;
    for (i, raw_answer) in poll.answers.iter().enumerate() {
        // `InputPollAnswer` is send-only and never received.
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

/// A grammers `Message` as schema `message`, with chat and sender from
/// grammers' peer map.
/// A live message: its own fields, with the users and chats it references
/// (forward origin, `via_bot`, new members, …) resolved from the update's
/// lists; its sender and chat come from grammers' peers.
fn message_json(message: &Message, users: &[tl::enums::User], chats: &[tl::enums::Chat]) -> Value {
    let mut value = raw_message_json(&message.raw, users, chats);
    let (from_user, sender_chat) = match message.sender() {
        Some(Peer::User(user)) => (user_json(user), Value::Null),
        // Anonymous admins and channel posts.
        Some(peer @ (Peer::Group(_) | Peer::Channel(_) | Peer::Community(_))) => {
            (Value::Null, peer_json(peer))
        }
        None => (Value::Null, Value::Null),
    };
    if let Some(chat) = message.peer() {
        value["chat"] = peer_json(chat);
    }
    value["from_user"] = from_user;
    value["sender_chat"] = sender_chat;
    value
}

/// An `Update` as an envelope: `new_message` / `edited_message` /
/// `callback_query` / `inline_query` / `chosen_inline_result` /
/// `deleted_messages` / `user_status` / `poll` / `chat_member_updated` /
/// `chat_join_request`, else `raw`. `users` and `chats` are the peers it
/// arrived with.
pub(crate) fn update_json(
    update: &Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match update {
        Update::NewMessage(message) => versioned(
            json!({"type": "new_message", "message": message_json(message, users, chats)}),
        ),
        Update::MessageEdited(message) => versioned(
            json!({"type": "edited_message", "message": message_json(message, users, chats)}),
        ),
        Update::CallbackQuery(query) => versioned(json!({
            "type": "callback_query",
            "callback_query": callback_query_json(query),
        })),
        Update::InlineQuery(query) => versioned(json!({
            "type": "inline_query",
            "inline_query": inline_query_json(query),
        })),
        Update::MessageDeleted(deletion) => {
            updates::deleted_messages_json(deletion.channel_id(), deletion.messages())
        }
        Update::InlineSend(send) => match &send.raw {
            tl::enums::Update::BotInlineSend(raw) => updates::chosen_inline_result_json(raw, users),
            _ => raw_envelope(),
        },
        Update::Raw(raw) => raw_update_json(&raw.raw, users, chats),
        _ => raw_envelope(),
    }
}

/// A raw update (one grammers has no type for) as its envelope: scheduled
/// messages, user statuses, polls, join requests and member changes, else
/// `raw`.
fn raw_update_json(
    update: &tl::enums::Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match update {
        // Scheduled messages reach message handlers, marked as such.
        tl::enums::Update::NewScheduledMessage(update) => {
            let mut message = raw_message_json(&update.message, users, chats);
            message["scheduled"] = json!(true);
            versioned(json!({"type": "new_message", "message": message}))
        }
        tl::enums::Update::UserStatus(status) => updates::user_status_json(status, users),
        tl::enums::Update::MessagePoll(poll) => updates::poll_update_json(poll),
        tl::enums::Update::BotChatInviteRequester(request) => {
            updates::chat_join_request_json(request, users, chats)
        }
        tl::enums::Update::Story(update) => stories::story_update_json(update, users, chats),
        tl::enums::Update::ReadStories(update) => stories::stories_read_json(update, users, chats),
        tl::enums::Update::StoriesStealthMode(update) => stories::stealth_mode_update_json(update),
        update @ (tl::enums::Update::SentStoryReaction(_)
        | tl::enums::Update::NewStoryReaction(_)) => {
            stories::story_reaction_update_json(update, users, chats).unwrap_or_else(raw_envelope)
        }
        tl::enums::Update::BotMessageReaction(update) => {
            updates::message_reaction_json(update, users, chats)
        }
        tl::enums::Update::BotMessageReactions(update) => {
            updates::message_reaction_count_json(update, users, chats)
        }
        other => {
            updates::chat_member_updated_json(other, users, chats).unwrap_or_else(raw_envelope)
        }
    }
}

/// The envelope of an update no typed handler takes (raw handlers still
/// get it).
fn raw_envelope() -> Value {
    versioned(json!({"type": "raw", "name": "raw"}))
}

/// A `CallbackQuery` update as schema `callback_query`.
fn callback_query_json(query: &CallbackQuery) -> Value {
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
        // grammers only builds callback queries from the two above.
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
    // Non-UTF-8 data travels as base64 (`data_b64`); Pyrogram keeps it as bytes.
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
pub(crate) fn pack_inline_message_id(id: &tl::enums::InputBotInlineMessageId) -> String {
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

/// The inverse of `pack_inline_message_id`; `None` for a string that is not
/// a packed inline message id.
pub(crate) fn unpack_inline_message_id(packed: &str) -> Option<tl::enums::InputBotInlineMessageId> {
    let bytes = crate::file_id::b64_urlsafe_decode(packed)?;
    let i32_at = |at: usize| Some(i32::from_le_bytes(bytes.get(at..at + 4)?.try_into().ok()?));
    let i64_at = |at: usize| Some(i64::from_le_bytes(bytes.get(at..at + 8)?.try_into().ok()?));
    match bytes.len() {
        20 => Some(tl::enums::InputBotInlineMessageId::Id(
            tl::types::InputBotInlineMessageId {
                dc_id: i32_at(0)?,
                id: i64_at(4)?,
                access_hash: i64_at(12)?,
            },
        )),
        24 => Some(tl::enums::InputBotInlineMessageId::Id64(
            tl::types::InputBotInlineMessageId64 {
                dc_id: i32_at(0)?,
                owner_id: i64_at(4)?,
                id: i32_at(12)?,
                access_hash: i64_at(16)?,
            },
        )),
        _ => None,
    }
}

/// An `InlineQuery` update as schema `inline_query`.
fn inline_query_json(query: &InlineQuery) -> Value {
    let from_user = query.sender().map(user_json);
    let (chat_type, location) = match &query.raw {
        tl::enums::Update::BotInlineQuery(raw) => (
            raw.peer_type
                .as_ref()
                .and_then(|peer_type| match peer_type {
                    tl::enums::InlineQueryPeerType::SameBotPm => Some("bot"),
                    tl::enums::InlineQueryPeerType::Pm => Some("private"),
                    tl::enums::InlineQueryPeerType::Chat => Some("group"),
                    tl::enums::InlineQueryPeerType::Megagroup => Some("supergroup"),
                    tl::enums::InlineQueryPeerType::Broadcast => Some("channel"),
                    tl::enums::InlineQueryPeerType::BotPm => None,
                }),
            raw.geo.as_ref().map_or(Value::Null, location_media_json),
        ),
        _ => (None, Value::Null),
    };

    versioned(json!({
        "id": query.query_id().to_string(),
        "from_user": from_user,
        "query": query.text(),
        "offset": query.offset(),
        "chat_type": chat_type,
        "location": location,
    }))
}

/// A raw TL user as schema `user`.
pub(crate) fn raw_user_json(user: &tl::enums::User) -> Value {
    match user {
        tl::enums::User::User(u) => {
            let dc_id = u.photo.as_ref().and_then(|photo| match photo {
                tl::enums::UserProfilePhoto::Photo(photo) => Some(photo.dc_id),
                tl::enums::UserProfilePhoto::Empty => None,
            });
            // Pyrogram leaves bots without a status.
            let (status, last_online_date, next_offline_date) = if u.bot {
                (None, None, None)
            } else {
                user_status_fields(u.status.as_ref())
            };
            versioned(json!({
                "id": u.id,
                "is_self": u.is_self,
                "is_contact": u.contact,
                "is_mutual_contact": u.mutual_contact,
                "is_deleted": u.deleted,
                "is_bot": u.bot,
                "is_verified": u.verified,
                "is_restricted": u.restricted,
                "is_scam": u.scam,
                "is_fake": u.fake,
                "is_support": u.support,
                "is_premium": u.premium,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "status": status,
                "last_online_date": last_online_date,
                "next_offline_date": next_offline_date,
                "username": u.username,
                "language_code": u.lang_code,
                "emoji_status": profile::emoji_status_json(u.emoji_status.as_ref()),
                "dc_id": dc_id,
                "phone_number": u.phone,
                "photo": profile::user_photo_json(u),
                "restrictions": profile::restrictions_json(u.restriction_reason.as_deref()),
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
pub(crate) fn admin_rights_json(rights: &tl::enums::ChatAdminRights) -> Value {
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
        "can_manage_topics": rights.manage_topics,
        "can_post_stories": rights.post_stories,
        "can_edit_stories": rights.edit_stories,
        "can_delete_stories": rights.delete_stories,
    })
}

/// Banned rights as schema `banned_rights` (Pyrogram's `ChatPermissions`):
/// the wire flags deny, these allow.
pub(crate) fn banned_rights_json(rights: &tl::enums::ChatBannedRights) -> Value {
    let tl::enums::ChatBannedRights::Rights(rights) = rights;
    json!({
        "until_date": rights.until_date,
        "can_send_messages": !rights.send_messages,
        "can_send_media_messages": !rights.send_media,
        // Allowed if any of the four kinds is, as in Pyrogram.
        "can_send_other_messages": !(rights.send_stickers
            && rights.send_gifs
            && rights.send_games
            && rights.send_inline),
        "can_send_polls": !rights.send_polls,
        "can_add_web_page_previews": !rights.embed_links,
        "can_change_info": !rights.change_info,
        "can_invite_users": !rights.invite_users,
        "can_pin_messages": !rights.pin_messages,
        // past Pyrogram 2.0.106: media kinds one by one, and topics
        "can_send_photos": !(rights.send_media || rights.send_photos),
        "can_send_videos": !(rights.send_media || rights.send_videos),
        "can_send_video_notes": !(rights.send_media || rights.send_roundvideos),
        "can_send_audios": !(rights.send_media || rights.send_audios),
        "can_send_voice_notes": !(rights.send_media || rights.send_voices),
        "can_send_documents": !(rights.send_media || rights.send_docs),
        "can_manage_topics": !rights.manage_topics,
    })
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

/// A schema `chat` with only id and type, for peers the reply did not include.
pub(crate) fn chat_json_stub(id: i64, chat_type: &str) -> Value {
    versioned(json!({
        "id": id,
        "type": chat_type,
        "title": None::<String>,
        "username": None::<String>,
        "first_name": None::<String>,
        "last_name": None::<String>,
    }))
}

/// A raw TL user as schema `chat` (a private conversation).
fn raw_user_chat_json(user: &tl::enums::User) -> Value {
    let tl::enums::User::User(u) = user else {
        let tl::enums::User::Empty(empty) = user else {
            unreachable!("users are full or empty")
        };
        return chat_json_stub(marked_user_id(empty.id), "private");
    };
    let dc_id = u.photo.as_ref().and_then(|photo| match photo {
        tl::enums::UserProfilePhoto::Photo(photo) => Some(photo.dc_id),
        tl::enums::UserProfilePhoto::Empty => None,
    });
    versioned(json!({
        "id": marked_user_id(u.id),
        "type": if u.bot { "bot" } else { "private" },
        "is_verified": u.verified,
        "is_restricted": u.restricted,
        "is_scam": u.scam,
        "is_fake": u.fake,
        "is_support": u.support,
        "title": None::<String>,
        "username": u.username,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "photo": profile::user_photo_json(u),
        "restrictions": profile::restrictions_json(u.restriction_reason.as_deref()),
        "dc_id": dc_id,
    }))
}

/// A raw TL chat (basic group, channel, supergroup) as schema `chat`.
fn raw_chat_json(chat: &tl::enums::Chat) -> Value {
    let photo_dc = |photo: &tl::enums::ChatPhoto| match photo {
        tl::enums::ChatPhoto::Photo(photo) => Some(photo.dc_id),
        tl::enums::ChatPhoto::Empty => None,
    };
    let permissions = |rights: &Option<tl::enums::ChatBannedRights>| {
        rights.as_ref().map_or(Value::Null, banned_rights_json)
    };
    match chat {
        tl::enums::Chat::Chat(c) => {
            let id = marked_chat_id(c.id);
            versioned(json!({
                "id": id,
                "type": "group",
                "title": c.title,
                "is_creator": c.creator,
                "photo": profile::group_photo_json(&c.photo, id, 0),
                "permissions": permissions(&c.default_banned_rights),
                "members_count": c.participants_count,
                "dc_id": photo_dc(&c.photo),
                "has_protected_content": c.noforwards,
                "username": None::<String>,
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::Channel(c) => {
            let id = marked_channel_id(c.id);
            versioned(json!({
                "id": id,
                "type": if c.megagroup { "supergroup" } else { "channel" },
                "is_verified": c.verified,
                "is_restricted": c.restricted,
                "is_creator": c.creator,
                "is_scam": c.scam,
                "is_fake": c.fake,
                "title": c.title,
                "username": c.username,
                "photo": profile::group_photo_json(&c.photo, id, c.access_hash.unwrap_or(0)),
                "restrictions": profile::restrictions_json(c.restriction_reason.as_deref()),
                "permissions": permissions(&c.default_banned_rights),
                "members_count": c.participants_count,
                "dc_id": photo_dc(&c.photo),
                "has_protected_content": c.noforwards,
                "is_forum": c.forum.then_some(true),
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::Forbidden(c) => versioned(json!({
            "id": marked_chat_id(c.id),
            "type": "group",
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        tl::enums::Chat::ChannelForbidden(c) => versioned(json!({
            "id": marked_channel_id(c.id),
            "type": if c.megagroup { "supergroup" } else { "channel" },
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        // Pyrogram has no chat type for communities (containers of linked
        // chats in the channel id space); the closest is a channel.
        tl::enums::Chat::Community(c) => {
            let id = marked_channel_id(c.id);
            versioned(json!({
                "id": id,
                "type": "channel",
                "is_creator": c.creator,
                "title": c.title,
                "photo": profile::group_photo_json(&c.photo, id, c.access_hash.unwrap_or(0)),
                "permissions": permissions(&c.default_banned_rights),
                "dc_id": photo_dc(&c.photo),
                "username": None::<String>,
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::CommunityForbidden(c) => versioned(json!({
            "id": marked_channel_id(c.id),
            "type": "channel",
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        tl::enums::Chat::Empty(c) => chat_json_stub(marked_chat_id(c.id), "group"),
    }
}

/// A raw message's chat, looked up in the reply's user/chat lists (a stub
/// when missing).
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

/// A raw message sender as `(from_user, sender_chat)`: users go to the
/// first, groups and channels (anonymous admins, channel posts) the second.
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

/// The message, user and chat lists of a `messages.Messages` reply.
pub(crate) fn messages_envelope_parts(
    res: &tl::enums::messages::Messages,
) -> (
    &[tl::enums::Message],
    &[tl::enums::User],
    &[tl::enums::Chat],
) {
    match res {
        tl::enums::messages::Messages::Messages(m) => (&m.messages, &m.users, &m.chats),
        tl::enums::messages::Messages::Slice(m) => (&m.messages, &m.users, &m.chats),
        tl::enums::messages::Messages::ChannelMessages(m) => (&m.messages, &m.users, &m.chats),
        // Only answers hashed requests; treated as no messages.
        tl::enums::messages::Messages::NotModified(_) => (&[], &[], &[]),
    }
}

/// A `messages.Messages` reply as `{"count", "messages"}`: the total the
/// server reports (the page's length when it reports none) and the page as
/// schema `message` objects.
pub(crate) fn messages_page_json(res: &tl::enums::messages::Messages) -> Value {
    let count = match res {
        tl::enums::messages::Messages::Slice(m) => m.count as usize,
        tl::enums::messages::Messages::ChannelMessages(m) => m.count as usize,
        tl::enums::messages::Messages::NotModified(m) => m.count as usize,
        tl::enums::messages::Messages::Messages(m) => m.messages.len(),
    };
    let (messages, users, chats) = messages_envelope_parts(res);
    let messages: Vec<Value> = messages
        .iter()
        .map(|message| raw_message_json(message, users, chats))
        .collect();
    json!({"count": count, "messages": messages})
}

/// A raw TL message as schema `message`, its peers looked up in the reply's
/// user/chat lists.
pub(crate) fn raw_message_json(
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
        // A deleted message: Pyrogram's `Message.empty`.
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

    let media_fields = media_object_fields(media, users, chats);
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

/// A user from the reply's list, or a stub with just the id (live updates
/// do not expose their users).
fn user_or_stub(users: &[tl::enums::User], user_id: i64) -> Value {
    find_user(users, user_id)
        .map(raw_user_json)
        .unwrap_or_else(|| versioned(json!({"id": user_id})))
}

/// A regular message's forward, via-bot, grouping, edit, view and signature
/// fields.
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
    set("effect_id", json!(m.effect));
    // On a link preview the flag places the preview, not a caption.
    set(
        "show_caption_above_media",
        json!(m.invert_media && !matches!(m.media, Some(tl::enums::MessageMedia::WebPage(_)))),
    );
    set(
        "link_preview_options",
        match &m.media {
            Some(tl::enums::MessageMedia::WebPage(w)) => {
                link_preview_options_json(w, m.invert_media)
            }
            _ => Value::Null,
        },
    );
    set(
        "reactions",
        m.reactions
            .as_ref()
            .map_or(Value::Null, reactions::message_reactions_json),
    );
    set(
        "reply_to_top_message_id",
        json!(match &m.reply_to {
            Some(tl::enums::MessageReplyHeader::Header(h)) => h.reply_to_top_id,
            _ => None,
        }),
    );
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

/// A service message's `service` kind and the field it fills; actions
/// Pyrogram has no kind for leave `service` null.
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
        A::GroupCall(a) => match a.duration {
            Some(duration) => (
                "video_chat_ended",
                "video_chat_ended",
                json!({"duration": duration}),
            ),
            None => ("video_chat_started", "video_chat_started", json!({})),
        },
        A::GroupCallScheduled(a) => (
            "video_chat_scheduled",
            "video_chat_scheduled",
            json!({"start_date": a.schedule_date}),
        ),
        A::InviteToGroupCall(a) => (
            "video_chat_members_invited",
            "video_chat_members_invited",
            json!({"users": a.users.iter().map(|&id| user_or_stub(users, id)).collect::<Vec<_>>()}),
        ),
        A::WebViewDataSentMe(a) => (
            "web_app_data",
            "web_app_data",
            json!({"data": a.data, "button_text": a.text}),
        ),
        A::RequestedPeerSentMe(a) => {
            let (kind, value) =
                shared_peers::shared_peers_fields(a.button_id, Some(&a.peers), None);
            (kind, kind, value)
        }
        A::RequestedPeer(a) => {
            let (kind, value) =
                shared_peers::shared_peers_fields(a.button_id, None, Some(&a.peers));
            (kind, kind, value)
        }
        action => {
            let mut map = serde_json::Map::new();
            if let Some((kind, value)) = forum::topic_action_fields(action) {
                map.insert("service".into(), json!(kind));
                map.insert(kind.into(), value);
                // A topic's first message opens its thread.
                if kind == "forum_topic_created" {
                    map.insert("message_thread_id".into(), json!(m.id));
                    map.insert("is_topic_message".into(), json!(true));
                }
            }
            return map;
        }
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
    let (reply_to_message_id, message_thread_id, is_topic_message) = match reply_to {
        // In a forum topic, a message that replies to no other one replies
        // to the topic's first message, which is the thread id.
        Some(tl::enums::MessageReplyHeader::Header(h)) => (
            h.reply_to_msg_id,
            h.reply_to_top_id.or(if h.forum_topic {
                h.reply_to_msg_id
            } else {
                None
            }),
            h.forum_topic.then_some(true),
        ),
        _ => (None, None, None),
    };
    // the part of the replied-to message a reply quotes
    let quote = match reply_to {
        Some(tl::enums::MessageReplyHeader::Header(h)) => match &h.quote_text {
            Some(text) => json!({
                "text": text,
                "entities": entities_value(h.quote_entities.as_deref()),
                "position": h.quote_offset,
                "is_manual": h.quote,
            }),
            None => Value::Null,
        },
        _ => Value::Null,
    };
    let value = json!({
        "id": id,
        "date": (date != 0).then_some(date),
        "outgoing": outgoing,
        "chat": raw_peer_chat_json(peer_id, users, chats),
        "from_user": from_user,
        "sender_chat": sender_chat,
        "reply_to_message_id": reply_to_message_id,
        "message_thread_id": message_thread_id,
        "is_topic_message": is_topic_message,
        "quote": quote,
    });
    let Value::Object(map) = value else {
        unreachable!("built as an object")
    };
    map
}

/// A message with only id, chat, text and direction set, for send/edit
/// replies that do not echo a full message.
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
pub(crate) fn peer_from_marked(chat_id: i64) -> tl::enums::Peer {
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

/// A raw `Peer`'s marked (Bot API) id.
fn raw_peer_marked_id(peer: &tl::enums::Peer) -> i64 {
    match peer {
        tl::enums::Peer::User(p) => marked_user_id(p.user_id),
        tl::enums::Peer::Chat(p) => marked_chat_id(p.chat_id),
        tl::enums::Peer::Channel(p) => marked_channel_id(p.channel_id),
    }
}

/// A raw message's peer; `None` for `messageEmpty`.
fn message_peer_id(message: &tl::enums::Message) -> Option<&tl::enums::Peer> {
    match message {
        tl::enums::Message::Message(m) => Some(&m.peer_id),
        tl::enums::Message::Service(m) => Some(&m.peer_id),
        tl::enums::Message::Empty(_) => None,
    }
}

/// A raw TL dialog as schema `dialog`, its chat and top message looked up in
/// the reply's lists (`top_message` is null when not found).
pub(crate) fn dialog_json(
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

/// The edited message echoed by a `messages.editMessage` reply. Should the
/// reply not include it (not seen in practice), a message is built from the
/// call arguments so the method still returns one.
pub(crate) fn edited_message_json(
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

    // Fallback: not echoed.
    let message = bare_message(message_id, chat_id, text, true);
    raw_message_json(&tl::enums::Message::Message(message), &[], &[])
}

/// The update, user and chat lists of an `Updates` reply (none for the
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

/// The message of a new-message update.
fn new_message(update: &tl::enums::Update) -> Option<&tl::enums::Message> {
    match update {
        tl::enums::Update::NewMessage(u) => Some(&u.message),
        tl::enums::Update::NewChannelMessage(u) => Some(&u.message),
        tl::enums::Update::NewScheduledMessage(u) => Some(&u.message),
        _ => None,
    }
}

/// The first new message of an `Updates` reply as schema `message`, such as
/// the service message a pin produces.
pub(crate) fn first_new_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    let message = list?.iter().find_map(new_message)?;
    Some(raw_message_json(message, users, chats))
}

/// The poll an `Updates` reply carries, as schema `poll`: a poll-results
/// update (votes), or an edited message's poll (a stopped poll). `None` when
/// neither is there.
pub(crate) fn updates_poll_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, _, _) = updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::MessagePoll(update) => update.poll.as_ref().map(|poll| {
            poll_media_json(&tl::types::MessageMediaPoll {
                poll: poll.clone(),
                results: update.results.clone(),
                attached_media: None,
            })
        }),
        tl::enums::Update::EditMessage(tl::types::UpdateEditMessage { message, .. })
        | tl::enums::Update::EditChannelMessage(tl::types::UpdateEditChannelMessage {
            message,
            ..
        }) => match message {
            tl::enums::Message::Message(tl::types::Message {
                media: Some(tl::enums::MessageMedia::Poll(poll)),
                ..
            }) => Some(poll_media_json(poll)),
            _ => None,
        },
        _ => None,
    })
}

/// The edited message an `Updates` reply echoes, as schema `message`.
pub(crate) fn updates_edited_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::EditMessage(u) => Some(raw_message_json(&u.message, users, chats)),
        tl::enums::Update::EditChannelMessage(u) => {
            Some(raw_message_json(&u.message, users, chats))
        }
        _ => None,
    })
}

/// Every new message of an `Updates` reply, in order, as schema `message`
/// (forwards, albums).
pub(crate) fn new_messages_json(updates: &tl::enums::Updates) -> Vec<Value> {
    let (list, users, chats) = updates_parts(updates);
    list.unwrap_or_default()
        .iter()
        .filter_map(new_message)
        .map(|message| raw_message_json(message, users, chats))
        .collect()
}

/// The sent message echoed by a `messages.sendMessage`/`sendMedia` reply;
/// with several echoed, the one `updateMessageId` binds to `random_id`.
/// Should the reply not include it (not seen in practice), a message is
/// built from the call arguments; `media_kind` is the sent media's kind
/// (`None` for text).
pub(crate) fn sent_message_json(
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

    // Fallback: not echoed. `updateMessageId` may still give the id.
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
        let (text, caption) = text_and_caption(&json!(kind), text);
        value["media"] = json!(kind);
        value["text"] = json!(text);
        value["caption"] = json!(caption);
    }
    value
}

/// The `updateShortSentMessage` echo of a private-chat send as schema
/// `message`. It carries no peers: `chat` is left null for the caller to
/// fill, and the sender stays unset.
fn short_sent_message_json(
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
    value["chat"] = Value::Null;
    value
}

/// A raw channel participant (supergroup/channel) as schema `chat_member`,
/// with Pyrogram's `ChatMember` fields; a banned or departed chat (not a
/// user) is the member's `chat`.
pub(crate) fn channel_member_json(
    participant: &tl::enums::ChannelParticipant,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let user = |id: i64| find_user(users, id).map_or(Value::Null, raw_user_json);
    let peer_user_or_chat = |peer: &tl::enums::Peer| match peer {
        tl::enums::Peer::User(p) => (user(p.user_id), Value::Null),
        other => (Value::Null, raw_peer_chat_json(other, users, chats)),
    };
    let fields = match participant {
        tl::enums::ChannelParticipant::Creator(p) => json!({
            "status": MEMBER_STATUS_OWNER,
            "user": user(p.user_id),
            "custom_title": p.rank,
            "privileges": admin_rights_json(&p.admin_rights),
        }),
        tl::enums::ChannelParticipant::Admin(p) => json!({
            "status": MEMBER_STATUS_ADMIN,
            "user": user(p.user_id),
            "joined_date": p.date,
            "promoted_by": user(p.promoted_by),
            "invited_by": p.inviter_id.map_or(Value::Null, user),
            "custom_title": p.rank,
            "can_be_edited": p.can_edit,
            "privileges": admin_rights_json(&p.admin_rights),
        }),
        tl::enums::ChannelParticipant::Participant(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
        }),
        tl::enums::ChannelParticipant::ParticipantSelf(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
        }),
        tl::enums::ChannelParticipant::Banned(p) => {
            let tl::enums::ChatBannedRights::Rights(rights) = &p.banned_rights;
            let (member_user, member_chat) = peer_user_or_chat(&p.peer);
            let permissions = banned_rights_json(&p.banned_rights);
            json!({
                "status": if rights.view_messages {
                    MEMBER_STATUS_BANNED
                } else {
                    MEMBER_STATUS_RESTRICTED
                },
                "user": member_user,
                "chat": member_chat,
                "until_date": rights.until_date,
                "joined_date": p.date,
                "is_member": !p.left,
                "restricted_by": user(p.kicked_by),
                "permissions": permissions,
                "banned_rights": permissions,
            })
        }
        tl::enums::ChannelParticipant::Left(p) => {
            let (member_user, member_chat) = peer_user_or_chat(&p.peer);
            json!({"status": MEMBER_STATUS_LEFT, "user": member_user, "chat": member_chat})
        }
    };
    versioned(fields)
}

/// A raw basic-group participant as schema `chat_member`.
pub(crate) fn chat_member_json(
    participant: &tl::enums::ChatParticipant,
    users: &[tl::enums::User],
) -> Value {
    let user = |id: i64| find_user(users, id).map_or(Value::Null, raw_user_json);
    let fields = match participant {
        tl::enums::ChatParticipant::Creator(p) => json!({
            "status": MEMBER_STATUS_OWNER,
            "user": user(p.user_id),
        }),
        tl::enums::ChatParticipant::Admin(p) => json!({
            "status": MEMBER_STATUS_ADMIN,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
        }),
        tl::enums::ChatParticipant::Participant(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
        }),
    };
    versioned(fields)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn login_url_buttons_keep_their_login_fields() {
        let button = tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
            style: None,
            text: "log in".into(),
            r#type: tl::enums::InlineButtonType::UrlAuth(tl::types::InlineButtonTypeUrlAuth {
                fwd_text: Some("fw".into()),
                url: "https://l".into(),
                button_id: 7,
            }),
        });
        assert_eq!(
            inline_button_json(&button),
            json!({"text": "log in",
                   "login_url": {"url": "https://l", "forward_text": "fw", "button_id": 7}})
        );
    }

    #[test]
    fn messages_carry_their_effect() {
        let mut message = bare_message(4, 42, "boom", false);
        message.effect = Some(5_104_841_245_755_180_586);
        let raw = tl::enums::Message::Message(message);
        assert_eq!(
            raw_message_json(&raw, &[], &[])["effect_id"],
            5_104_841_245_755_180_586_i64
        );
        let plain = tl::enums::Message::Message(bare_message(4, 42, "plain", false));
        assert!(raw_message_json(&plain, &[], &[])["effect_id"].is_null());
    }

    #[test]
    fn inverted_media_shows_the_caption_above_unless_it_is_a_link_preview() {
        let mut message = bare_message(4, 42, "caption", false);
        message.invert_media = true;
        let raw = tl::enums::Message::Message(message.clone());
        assert_eq!(
            raw_message_json(&raw, &[], &[])["show_caption_above_media"],
            true
        );

        message.media = Some(tl::enums::MessageMedia::WebPage(
            tl::types::MessageMediaWebPage {
                force_large_media: false,
                force_small_media: false,
                manual: false,
                safe: false,
                webpage: tl::enums::WebPage::Empty(tl::types::WebPageEmpty { id: 1, url: None }),
            },
        ));
        let raw = tl::enums::Message::Message(message);
        let value = raw_message_json(&raw, &[], &[]);
        assert_eq!(value["show_caption_above_media"], false);
        // the flag places the preview instead
        assert_eq!(
            value["link_preview_options"],
            json!({
                "is_disabled": false,
                "url": null,
                "prefer_small_media": false,
                "prefer_large_media": false,
                "show_above_text": true,
            })
        );
    }

    #[test]
    fn referenced_users_resolve_from_the_lists_given() {
        let mut message = bare_message(4, 42, "fwd", false);
        message.fwd_from = Some(tl::enums::MessageFwdHeader::Header(
            tl::types::MessageFwdHeader {
                imported: false,
                saved_out: false,
                from_id: Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
                from_name: None,
                date: 7,
                channel_post: None,
                post_author: None,
                saved_from_peer: None,
                saved_from_msg_id: None,
                saved_from_id: None,
                saved_from_name: None,
                saved_date: None,
                psa_type: None,
            },
        ));
        message.via_bot_id = Some(42);
        let raw = tl::enums::Message::Message(message);

        let users = [raw_user(None)];
        let resolved = raw_message_json(&raw, &users, &[]);
        assert_eq!(resolved["forward_from"]["first_name"], "Alice");
        assert_eq!(resolved["via_bot"]["first_name"], "Alice");

        // without the lists, only the ids are known
        let bare = raw_message_json(&raw, &[], &[]);
        assert_eq!(bare["forward_from"]["id"], 42);
        assert!(bare["forward_from"]["first_name"].is_null());
    }

    #[test]
    fn scheduled_messages_reach_message_handlers_marked() {
        let update = tl::enums::Update::NewScheduledMessage(tl::types::UpdateNewScheduledMessage {
            message: tl::enums::Message::Message(bare_message(4, 42, "later", true)),
        });
        let envelope = raw_update_json(&update, &[], &[]);
        assert_eq!(envelope["type"], "new_message");
        assert_eq!(envelope["message"]["scheduled"], true);
        assert_eq!(envelope["message"]["id"], 4);
    }

    fn avatar_photo(dc_id: i32) -> tl::enums::UserProfilePhoto {
        tl::enums::UserProfilePhoto::Photo(tl::types::UserProfilePhoto {
            has_video: false,
            personal: false,
            photo_id: 0x1234,
            stripped_thumb: None,
            dc_id,
        })
    }

    pub(super) fn raw_user(photo: Option<tl::enums::UserProfilePhoto>) -> tl::enums::User {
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
            bot_forum_sidebar: false,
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
            linked_community_id: None,
        })
    }

    /// Users carry Pyrogram's profile fields; bots have no status.
    #[test]
    fn raw_users_carry_profile_fields() {
        let mut user = raw_user(Some(avatar_photo(4)));
        if let tl::enums::User::User(u) = &mut user {
            u.premium = true;
            u.phone = Some("123".into());
            u.access_hash = Some(77);
            u.status = Some(tl::enums::UserStatus::Offline(
                tl::types::UserStatusOffline { was_online: 5 },
            ));
        }
        let value = raw_user_json(&user);
        assert_eq!(value["is_premium"], true);
        assert_eq!(value["phone_number"], "123");
        assert_eq!(value["status"], "offline");
        assert_eq!(value["last_online_date"], 5);
        assert_eq!(
            value["photo"]["big_file_id"],
            crate::file_id::pack_chat_photo_file_id(0x1234, 4, 42, 77, true)
        );
        assert!(value["restrictions"].is_null());

        if let tl::enums::User::User(u) = &mut user {
            u.bot = true;
        }
        assert!(raw_user_json(&user)["status"].is_null());
    }

    /// `dc_id` is the profile photo's DC, `null` without a photo.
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
            in_news: false,
            forum_sidebar: false,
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
            linked_community_id: None,
            pinned_msg_id: None,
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

    /// A user chat is typed `private` or `bot`.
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

    /// Basic groups are `group`; channels are `channel` or `supergroup` by
    /// the megagroup flag. Ids are marked.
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

    /// Forums are marked; other chats leave `is_forum` null, not false.
    #[test]
    fn raw_chat_json_marks_forums() {
        assert_eq!(
            raw_chat_json(&tl_channel(7, "Team", true)).pointer("/is_forum"),
            Some(&Value::Null)
        );
        let tl::enums::Chat::Channel(mut forum) = tl_channel(7, "Team", true) else {
            unreachable!("tl_channel builds a channel")
        };
        forum.forum = true;
        assert_eq!(
            raw_chat_json(&tl::enums::Chat::Channel(forum)).pointer("/is_forum"),
            Some(&json!(true))
        );
    }

    /// The edited message comes out with marked ids, the chat typed from the
    /// reply's chat list and the sender as `from_user`.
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

    /// A reply without the edited message falls back to the call arguments.
    #[test]
    fn edited_message_json_falls_back_to_the_call_arguments() {
        let value = edited_message_json(&tl::enums::Updates::TooLong, -100123, 9, "v3");
        assert_eq!(value.pointer("/id"), Some(&json!(9)));
        assert_eq!(value.pointer("/text"), Some(&json!("v3")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
    }

    /// Text vs caption routing.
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
        // messageMediaEmpty is no media.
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

        // Media Pyrogram has no type for counts as none.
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

    /// A link preview keeps the message a text (so `filters.text` matches)
    /// and fills `web_page`; a pending preview is no media.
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

    fn inline_button(
        text: &str,
        r#type: tl::enums::InlineButtonType,
    ) -> tl::enums::KeyboardInlineButton {
        tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
            style: None,
            text: text.to_string(),
            r#type,
        })
    }

    /// A message's inline keyboard is converted; no markup stays `None`.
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
                force_reply: false,
                rows: vec![tl::enums::KeyboardInlineButtonRow::Row(
                    tl::types::KeyboardInlineButtonRow {
                        buttons: vec![
                            inline_button(
                                "A",
                                tl::enums::InlineButtonType::Callback(
                                    tl::types::InlineButtonTypeCallback {
                                        requires_password: false,
                                        data: b"a".to_vec(),
                                    },
                                ),
                            ),
                            inline_button(
                                "B",
                                tl::enums::InlineButtonType::Url(tl::types::InlineButtonTypeUrl {
                                    url: "https://x".to_string(),
                                }),
                            ),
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

    /// A deleted message (`messageEmpty`) is just its id and `empty`.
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

    /// Every `messages.Messages` variant yields its message and peer lists.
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
        // The messages convert with the reply's peers.
        let value = raw_message_json(&messages[0], users, chats);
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

    /// Group sends echo a full `Updates`: the chat is typed from its chat
    /// list and the sender is `from_user`.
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

    /// With several messages echoed, the one `updateMessageId` binds to our
    /// `random_id` is returned.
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

    /// `updateShortSentMessage`: wire id, date, out and media, the input's
    /// text and reply, and a null chat for the caller to fill.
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

        // With media, the text is the caption.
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

    /// `sent_message_json` handles the short echo too.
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

    /// A reply without the sent message falls back to the call arguments.
    #[test]
    fn sent_message_json_falls_back_to_the_call_arguments() {
        let value = sent_message_json(&tl::enums::Updates::TooLong, -100123, "v3", None, 7, None);
        assert_eq!(value.pointer("/id"), Some(&json!(0)));
        assert_eq!(value.pointer("/text"), Some(&json!("v3")));
        assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
        assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
        assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
    }

    // -- photos ---------------------------------------------------------------

    /// A raw TL photo with sizes of mixed kinds, in wire order.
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

    /// The largest size gives the photo's dimensions and `file_id`; each
    /// smaller plain (not progressive) size becomes a thumbnail.
    #[test]
    fn photo_media_json_builds_the_pyrogram_photo() {
        let value = photo_media_json(&tl_photo_media()).expect("photo present");
        assert_eq!(value.pointer("/width"), Some(&json!(1280)));
        assert_eq!(value.pointer("/height"), Some(&json!(720)));
        assert_eq!(value.pointer("/file_size"), Some(&json!(8400)));
        assert_eq!(value.pointer("/date"), Some(&json!(60)));

        // Pinned by the golden vectors in file_id.rs.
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
    /// object is empty, as in Pyrogram.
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

    // -- polls ----------------------------------------------------------------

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

    /// A freshly sent poll: string id, `is_anonymous` from `public_voters`,
    /// no votes yet.
    #[test]
    fn updates_poll_json_reads_vote_results_and_edited_polls() {
        let media = tl_poll_media(false);
        let vote = tl::enums::Update::MessagePoll(tl::types::UpdateMessagePoll {
            peer: None,
            msg_id: None,
            top_msg_id: None,
            poll_id: 123456789,
            poll: Some(media.poll.clone()),
            results: media.results.clone(),
        });
        let updates = tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![vote],
            users: Vec::new(),
            chats: Vec::new(),
            date: 0,
            seq: 0,
        });
        let poll = updates_poll_json(&updates).expect("a poll");
        assert_eq!(poll.pointer("/id"), Some(&json!("123456789")));

        let mut message = bare_message(5, 42, "", true);
        message.media = Some(tl::enums::MessageMedia::Poll(Box::new(media)));
        let edited = tl::enums::Update::EditMessage(tl::types::UpdateEditMessage {
            message: tl::enums::Message::Message(message),
            pts: 0,
            pts_count: 0,
        });
        let updates = tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![edited],
            users: Vec::new(),
            chats: Vec::new(),
            date: 0,
            seq: 0,
        });
        assert!(updates_poll_json(&updates).is_some());

        let empty = tl::enums::Updates::TooLong;
        assert!(updates_poll_json(&empty).is_none());
    }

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

    /// `PollResults` gives per-option counts, the chosen and correct answers
    /// as 0-based ids, and the quiz explanation with its entities.
    #[test]
    fn poll_media_json_reports_votes_and_the_quiz_fields() {
        let mut media = tl_poll_media(true);
        let tl::enums::PollResults::Results(results) = &mut media.results;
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

    /// A poll message: kind `poll`, object in `poll`, no caption.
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

    // -- documents ------------------------------------------------------------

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
    /// VideoNote) and get a VIDEO file_id.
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
        // Verified against Pyrogram 2.0.106's `FileId.encode`.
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

    /// An `Animated` attribute wins over the Video one: the object is an
    /// Animation with the video's dimensions.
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

    /// The Audio attribute's `voice` flag splits voice notes from audio.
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

    /// A document with no recognized attribute is a plain Document; media
    /// Pyrogram has no type for counts as none.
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

        // Unknown media: no media.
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

    /// A photo send echo: the text is the caption and `photo` is filled.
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

    /// The short echo of a private photo send carries the photo.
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

    /// The no-echo fallback of a photo send keeps the media kind and caption.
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

    /// Location (an empty point keeps the kind but no object), venue,
    /// contact and dice messages; the text becomes the caption.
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

    /// A game message: identity and texts, the cover `photo`, and the
    /// optional `animation`.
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
        // The cover photo packs like a message photo.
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

    /// A dialog pairs its typed chat with its top message, matched by peer
    /// (`messageEmpty` skipped), plus the dialog's own counters.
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

    /// A dialog whose top message the reply lacks (or has only as
    /// `messageEmpty`) gets a `null` top message.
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
            manage_linked_peers: false,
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
            manage_linked_peers: false,
            manage_welcome_messages: false,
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
        for packed in [
            "AgAAABXNWwcAAAAA1v________8",
            "BAAAAAkDAAAAAAAANwAAAPf_________",
        ] {
            let unpacked = unpack_inline_message_id(packed).expect("a packed id");
            assert_eq!(pack_inline_message_id(&unpacked), packed);
        }
        assert!(unpack_inline_message_id("AgAAAA").is_none());
        assert!(unpack_inline_message_id("not base64!").is_none());
    }

    /// Forward, via-bot and grouping fields; users from the reply when
    /// present, stubs by id otherwise.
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
