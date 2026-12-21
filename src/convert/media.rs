//! Message media as schema JSON: documents and their per-kind views
//! (stickers, animations, …), photos, web pages, locations, venues,
//! contacts, dice, games and polls.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{
    FILE_TYPE_ANIMATION, FILE_TYPE_AUDIO, FILE_TYPE_DOCUMENT, FILE_TYPE_STICKER,
    FILE_TYPE_THUMBNAIL, FILE_TYPE_VIDEO, FILE_TYPE_VIDEO_NOTE, FILE_TYPE_VOICE,
    b64_urlsafe_encode, pack_document_file_id, pack_document_unique_id, pack_photo_file_id,
    pack_thumbnail_file_id,
};

use super::*;

// `Poll.type` values (Pyrogram's `PollType`).
const POLL_TYPE_QUIZ: &str = "quiz";
const POLL_TYPE_REGULAR: &str = "regular";

/// A document and the attributes the per-kind builders read.
pub(crate) struct DocumentParts<'a> {
    pub(crate) doc: &'a tl::types::Document,
    pub(crate) video: Option<&'a tl::types::DocumentAttributeVideo>,
    pub(crate) audio: Option<&'a tl::types::DocumentAttributeAudio>,
    pub(crate) sticker: Option<&'a tl::types::DocumentAttributeSticker>,
    pub(crate) file_name: Option<&'a str>,
}

pub(crate) fn document_parts(doc: &tl::types::Document) -> DocumentParts<'_> {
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
pub(crate) fn document_thumbs_json(parts: &DocumentParts<'_>) -> Value {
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
pub(crate) fn document_common_json(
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
pub(crate) fn document_media_json(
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
            map.extend(media_extras::video_message_fields(media));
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
pub(crate) fn sticker_json(
    doc: &tl::types::Document,
    parts: &DocumentParts<'_>,
    alt: &str,
) -> Value {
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
    // A custom emoji's id is its document's id.
    if doc
        .attributes
        .iter()
        .any(|a| matches!(a, tl::enums::DocumentAttribute::CustomEmoji(_)))
    {
        map.insert("custom_emoji_id".into(), json!(doc.id));
    }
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
pub(crate) fn animation_json(parts: &DocumentParts<'_>) -> Value {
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
pub(crate) fn web_page_json(page: &tl::types::WebPage) -> Value {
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
pub(crate) fn link_preview_options_json(
    media: &tl::types::MessageMediaWebPage,
    invert_media: bool,
) -> Value {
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
pub(crate) fn text_and_caption(media: &Value, raw_text: &str) -> (Option<String>, Option<String>) {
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
pub(crate) fn media_object_fields(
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
        giveaways::MEDIA_KIND_GIVEAWAY,
        giveaways::MEDIA_KIND_GIVEAWAY_WINNERS,
        payments::MEDIA_KIND_INVOICE,
        payments::MEDIA_KIND_PAID_MEDIA,
        checklists::MEDIA_KIND_CHECKLIST,
        media_extras::MEDIA_KIND_LIVE_PHOTO,
        widgets::MEDIA_KIND_WIDGET,
    ] {
        fields.insert(kind.into(), Value::Null);
    }

    let (media_kind, media_value, spoiler): (Value, Value, bool) = match media {
        None | Some(tl::enums::MessageMedia::Empty) => (json!(false), Value::Null, false),
        Some(tl::enums::MessageMedia::Photo(p)) => match media_extras::live_photo_json(p) {
            // A live photo keeps its still in `photo` too, as in the Bot API.
            Some(live) => {
                fields.insert(MEDIA_KIND_PHOTO.into(), live["photo"].clone());
                (json!(media_extras::MEDIA_KIND_LIVE_PHOTO), live, p.spoiler)
            }
            None => (
                json!(MEDIA_KIND_PHOTO),
                photo_media_json(p).unwrap_or(Value::Null),
                p.spoiler,
            ),
        },
        Some(tl::enums::MessageMedia::Poll(p)) => (
            json!(MEDIA_KIND_POLL),
            poll_media_json(p, users, chats),
            false,
        ),
        Some(tl::enums::MessageMedia::Geo(g)) => (
            json!(MEDIA_KIND_LOCATION),
            location_media_json(&g.geo),
            false,
        ),
        Some(tl::enums::MessageMedia::GeoLive(g)) => (
            json!(MEDIA_KIND_LOCATION),
            media_extras::live_location_json(g),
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
        Some(tl::enums::MessageMedia::Giveaway(g)) => (
            json!(giveaways::MEDIA_KIND_GIVEAWAY),
            giveaways::giveaway_json(g, users, chats),
            false,
        ),
        Some(tl::enums::MessageMedia::GiveawayResults(g)) => (
            json!(giveaways::MEDIA_KIND_GIVEAWAY_WINNERS),
            giveaways::giveaway_winners_json(g, users, chats),
            false,
        ),
        Some(tl::enums::MessageMedia::Invoice(i)) => (
            json!(payments::MEDIA_KIND_INVOICE),
            payments::invoice_json(i),
            false,
        ),
        Some(tl::enums::MessageMedia::PaidMedia(p)) => (
            json!(payments::MEDIA_KIND_PAID_MEDIA),
            payments::paid_media_json(p),
            false,
        ),
        Some(tl::enums::MessageMedia::ToDo(t)) => (
            json!(checklists::MEDIA_KIND_CHECKLIST),
            checklists::checklist_json(t, users, chats),
            false,
        ),
        Some(tl::enums::MessageMedia::Widget(w)) => (
            json!(widgets::MEDIA_KIND_WIDGET),
            widgets::widget_json(w),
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
pub(crate) fn photo_media_json(media: &tl::types::MessageMediaPhoto) -> Option<Value> {
    let tl::enums::Photo::Photo(photo) = media.photo.as_ref()? else {
        return None;
    };
    photo_json_from_photo(photo, media.ttl_seconds)
}

/// A geo point as schema `location`, with its `horizontal_accuracy` (past
/// Pyrogram 2.0.106); null when the point is empty.
pub(crate) fn location_media_json(geo: &tl::enums::GeoPoint) -> Value {
    match geo {
        tl::enums::GeoPoint::Point(point) => versioned(json!({
            "longitude": point.long,
            "latitude": point.lat,
            "horizontal_accuracy": point.accuracy_radius,
        })),
        tl::enums::GeoPoint::Empty => Value::Null,
    }
}

/// A `messageMediaVenue` as schema `venue`. An empty `venue_id` becomes
/// null (`venue_type` is kept as-is, like Pyrogram).
pub(crate) fn venue_media_json(media: &tl::types::MessageMediaVenue) -> Value {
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
pub(crate) fn contact_media_json(media: &tl::types::MessageMediaContact) -> Value {
    versioned(json!({
        "phone_number": media.phone_number,
        "first_name": media.first_name,
        "last_name": (!media.last_name.is_empty()).then(|| media.last_name.clone()),
        "user_id": (media.user_id != 0).then_some(media.user_id),
        "vcard": (!media.vcard.is_empty()).then(|| media.vcard.clone()),
    }))
}

/// A `messageMediaDice` as schema `dice`.
pub(crate) fn dice_media_json(media: &tl::types::MessageMediaDice) -> Value {
    versioned(json!({
        "emoji": media.emoticon,
        "value": media.value,
    }))
}

/// A `messageMediaGame` as schema `game`, with its cover `photo` and
/// optional `animation`.
pub(crate) fn game_media_json(media: &tl::types::MessageMediaGame) -> Value {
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
/// plain strings, as in Pyrogram's `Poll`; their entities (past Pyrogram
/// 2.0.106) come apart, in `question_entities` and `text_entities`. Media
/// attached to the poll, its quiz explanation and its options is
/// `PollMedia` (past Pyrogram 2.0.106).
pub(crate) fn poll_media_json(
    media: &tl::types::MessageMediaPoll,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::Poll::Poll(poll) = &media.poll;
    let (question, question_entities) = checklists::text_with_entities(&poll.question);
    let tl::enums::PollResults::Results(results) = &media.results;

    // Results align with answers by index; a missing one means zero votes.
    let empty = Vec::new();
    let option_results = results.results.as_deref().unwrap_or(&empty);

    let mut options = Vec::with_capacity(poll.answers.len());
    let mut chosen_option_id = Value::Null;
    let mut correct_option_ids = Vec::new();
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
                correct_option_ids.push(i);
            }
        }
        let mut option = json!({
            "text": text,
            "voter_count": voter_count,
            "data": b64_urlsafe_encode(&answer.option),
        });
        if let Value::Object(map) = &mut option {
            map.extend(polls::answer_extra_fields(answer, users, chats));
        }
        options.push(option);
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
        // a quiz may have several correct options; Pyrogram's field is the last
        "correct_option_id": correct_option_ids.last(),
        "correct_option_ids": (!correct_option_ids.is_empty()).then_some(&correct_option_ids),
        "explanation": results.solution,
        "explanation_entities": entities_value(results.solution_entities.as_deref()),
        "open_period": poll.close_period,
        "close_date": poll.close_date,
        "question_entities": question_entities,
        "allows_revoting": !poll.revoting_disabled,
        "members_only": poll.subscribers_only,
        "country_codes": poll.countries_iso2,
        "hide_results_until_closes": poll.hide_results_until_close,
        "shuffle_options": poll.shuffle_answers,
        "media": media
            .attached_media
            .as_ref()
            .map(|media| polls::poll_media_object(media, users, chats)),
        "explanation_media": results
            .solution_media
            .as_ref()
            .map(|media| polls::poll_media_object(media, users, chats)),
    }))
}
