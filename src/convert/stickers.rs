//! Sticker sets (past Pyrogram 2.0.106): a set with its stickers, and the
//! file a sticker upload makes.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{
    FILE_TYPE_STICKER, pack_document_file_id, pack_document_unique_id,
    pack_sticker_set_thumbnail_file_id, pack_sticker_set_thumbnail_unique_id,
};

use super::*;

/// A sticker set's kind, as the Bot API's `StickerSet.sticker_type` names
/// it: `regular`, `mask` or `custom_emoji`.
fn sticker_type(set: &tl::types::StickerSet) -> &'static str {
    if set.masks {
        "mask"
    } else if set.emojis {
        "custom_emoji"
    } else {
        "regular"
    }
}

/// The set's own thumbnail as schema `thumbnail`: its first plain size,
/// downloadable through a sticker-set thumbnail file_id. `null` when the
/// set has none (it shows its first sticker, or a custom emoji's).
fn sticker_set_thumbnail_json(set: &tl::types::StickerSet) -> Value {
    let (Some(thumbs), Some(dc_id), Some(version)) =
        (&set.thumbs, set.thumb_dc_id, set.thumb_version)
    else {
        return Value::Null;
    };
    thumbs
        .iter()
        .find_map(|thumb| match thumb {
            tl::enums::PhotoSize::Size(size) => Some(versioned(json!({
                "file_id": pack_sticker_set_thumbnail_file_id(
                    set.id,
                    set.access_hash,
                    dc_id,
                    version,
                ),
                "file_unique_id": pack_sticker_set_thumbnail_unique_id(set.id, version),
                "width": size.w,
                "height": size.h,
                "file_size": size.size,
            }))),
            _ => None,
        })
        .unwrap_or(Value::Null)
}

/// A sticker set as schema `sticker_set` (the Bot API's `StickerSet`):
/// its name, title, kind, stickers (each naming the set) and thumbnail.
/// `null` for `messages.stickerSetNotModified`, which a zero hash never
/// gets.
pub(crate) fn sticker_set_json(reply: &tl::enums::messages::StickerSet) -> Value {
    let tl::enums::messages::StickerSet::Set(reply) = reply else {
        return Value::Null;
    };
    let tl::enums::StickerSet::Set(set) = &reply.set;
    let stickers: Vec<Value> = reply
        .documents
        .iter()
        .filter_map(custom_emoji_sticker_json)
        .map(|mut sticker| {
            if let Value::Object(map) = &mut sticker {
                map.remove("set_id");
                map.insert("set_name".into(), json!(set.short_name));
            }
            sticker
        })
        .collect();
    versioned(json!({
        "name": set.short_name,
        "title": set.title,
        "sticker_type": sticker_type(set),
        "stickers": stickers,
        "thumbnail": sticker_set_thumbnail_json(set),
    }))
}

/// An uploaded sticker file as schema `file` (the Bot API's `File`): its
/// sticker file_id, unique id and size.
pub(crate) fn sticker_file_json(doc: &tl::types::Document) -> Value {
    versioned(json!({
        "file_id": pack_document_file_id(
            FILE_TYPE_STICKER,
            doc.id,
            doc.access_hash,
            doc.dc_id,
            &doc.file_reference,
        ),
        "file_unique_id": pack_document_unique_id(doc.id),
        "file_size": doc.size,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn document(id: i64, alt: &str) -> tl::enums::Document {
        tl::enums::Document::Document(tl::types::Document {
            id,
            access_hash: 2,
            file_reference: vec![1],
            date: 10,
            mime_type: "image/webp".into(),
            size: 300,
            thumbs: None,
            video_thumbs: None,
            dc_id: 2,
            attributes: vec![tl::enums::DocumentAttribute::Sticker(
                tl::types::DocumentAttributeSticker {
                    mask: false,
                    alt: alt.into(),
                    stickerset: tl::enums::InputStickerSet::Id(tl::types::InputStickerSetId {
                        id: 7,
                        access_hash: 8,
                    }),
                    mask_coords: None,
                },
            )],
        })
    }

    fn set(masks: bool, emojis: bool, thumbs: bool) -> tl::enums::messages::StickerSet {
        tl::enums::messages::StickerSet::Set(tl::types::messages::StickerSet {
            set: tl::enums::StickerSet::Set(tl::types::StickerSet {
                archived: false,
                official: false,
                masks,
                emojis,
                text_color: false,
                channel_emoji_status: false,
                creator: true,
                installed_date: None,
                id: 7,
                access_hash: 8,
                title: "Cats".into(),
                short_name: "cats_by_bot".into(),
                thumbs: thumbs.then(|| {
                    vec![tl::enums::PhotoSize::Size(tl::types::PhotoSize {
                        r#type: "s".into(),
                        w: 100,
                        h: 100,
                        size: 900,
                    })]
                }),
                thumb_dc_id: thumbs.then_some(2),
                thumb_version: thumbs.then_some(5),
                thumb_document_id: None,
                count: 2,
                hash: 0,
            }),
            packs: Vec::new(),
            keywords: Vec::new(),
            documents: vec![document(1, "😺"), document(2, "😿")],
        })
    }

    #[test]
    fn sets_name_their_stickers() {
        let value = sticker_set_json(&set(false, false, false));
        assert_eq!(value["name"], "cats_by_bot");
        assert_eq!(value["title"], "Cats");
        assert_eq!(value["sticker_type"], "regular");
        assert!(value["thumbnail"].is_null());
        let stickers = value["stickers"].as_array().unwrap();
        assert_eq!(stickers.len(), 2);
        assert_eq!(stickers[0]["emoji"], "😺");
        assert_eq!(stickers[1]["set_name"], "cats_by_bot");
        assert!(stickers[0].get("set_id").is_none());
        assert!(stickers[0].get("custom_emoji_id").is_none());
    }

    #[test]
    fn custom_emoji_carry_their_id() {
        let mut emoji = document(9, "");
        if let tl::enums::Document::Document(doc) = &mut emoji {
            doc.attributes = vec![tl::enums::DocumentAttribute::CustomEmoji(
                tl::types::DocumentAttributeCustomEmoji {
                    free: true,
                    text_color: false,
                    alt: "⭐".into(),
                    stickerset: tl::enums::InputStickerSet::EmojiDefaultTopicIcons,
                },
            )];
        }
        let value = custom_emoji_sticker_json(&emoji).unwrap();
        assert_eq!(value["custom_emoji_id"], 9);
        assert_eq!(value["emoji"], "⭐");
    }

    #[test]
    fn set_kinds_and_thumbnails() {
        assert_eq!(
            sticker_set_json(&set(true, false, false))["sticker_type"],
            "mask"
        );
        let emoji = sticker_set_json(&set(false, true, true));
        assert_eq!(emoji["sticker_type"], "custom_emoji");
        let thumbnail = &emoji["thumbnail"];
        assert_eq!(thumbnail["width"], 100);
        assert_eq!(thumbnail["file_size"], 900);
        let file_id = thumbnail["file_id"].as_str().unwrap();
        assert_eq!(
            file_id,
            pack_sticker_set_thumbnail_file_id(7, 8, 2, 5),
            "a sticker set thumbnail file id"
        );
        assert!(sticker_set_json(&tl::enums::messages::StickerSet::NotModified).is_null());
    }

    #[test]
    fn uploaded_files_carry_a_sticker_file_id() {
        let tl::enums::Document::Document(doc) = document(5, "") else {
            unreachable!()
        };
        let value = sticker_file_json(&doc);
        assert_eq!(value["file_size"], 300);
        let decoded =
            crate::file_id::unpack_sendable_file_id(value["file_id"].as_str().unwrap()).unwrap();
        assert_eq!((decoded.file_type, decoded.id), (FILE_TYPE_STICKER, 5));
    }
}
