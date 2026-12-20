//! Sticker sets past Pyrogram 2.0.106: the formats a sticker file comes
//! in, its upload (`messages.uploadMedia` to the set owner's chat), and the
//! `InputStickerSetItem` an `InputSticker` becomes.

use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, config_err, err_payload};
use crate::client::context::Ctx;
use crate::client::media::{MediaInput, Payload, upload_local};
use crate::file_id::unpack_sendable_file_id;

/// A sticker file's format, as the Bot API names it: `static` (WEBP or
/// PNG), `animated` (TGS) or `video` (WEBM).
#[derive(Clone, Copy, Debug, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub(crate) enum StickerFormat {
    Static,
    Animated,
    Video,
}

impl StickerFormat {
    /// Parse a `sticker_format` argument.
    pub(crate) fn parse(format: &str) -> PyResult<Self> {
        match format {
            "static" => Ok(Self::Static),
            "animated" => Ok(Self::Animated),
            "video" => Ok(Self::Video),
            other => Err(config_err(format!(
                "unknown sticker format {other:?}: use \"static\", \"animated\" or \"video\""
            ))),
        }
    }

    /// The mime type and file name a file of this format uploads with; a
    /// static sticker uploads as PNG when its path says so.
    fn mime_and_name(self, input: &MediaInput) -> (&'static str, &'static str) {
        match self {
            Self::Static => {
                let png = matches!(
                    input,
                    MediaInput::Local(Payload::Path(path))
                        if path.extension().is_some_and(|ext| ext.eq_ignore_ascii_case("png"))
                );
                if png {
                    ("image/png", "sticker.png")
                } else {
                    ("image/webp", "sticker.webp")
                }
            }
            Self::Animated => ("application/x-tgsticker", "sticker.tgs"),
            Self::Video => ("video/webm", "sticker.webm"),
        }
    }
}

/// Where a mask goes on a face (the Bot API's `MaskPosition`).
#[derive(Deserialize)]
pub(crate) struct MaskPositionArg {
    point: String,
    #[serde(default)]
    x_shift: f64,
    #[serde(default)]
    y_shift: f64,
    #[serde(default = "one")]
    scale: f64,
}

fn one() -> f64 {
    1.0
}

impl MaskPositionArg {
    /// As the wire's `maskCoords`: the point is `forehead`, `eyes`,
    /// `mouth` or `chin`.
    pub(crate) fn coords(&self) -> CoreResult<tl::enums::MaskCoords> {
        let n = match self.point.as_str() {
            "forehead" => 0,
            "eyes" => 1,
            "mouth" => 2,
            "chin" => 3,
            other => {
                return Err(err_payload(
                    "config",
                    format!(
                        "unknown mask point {other:?}: use \"forehead\", \"eyes\", \"mouth\" \
                         or \"chin\""
                    ),
                ));
            }
        };
        Ok(tl::enums::MaskCoords::Coords(tl::types::MaskCoords {
            n,
            x: self.x_shift,
            y: self.y_shift,
            zoom: self.scale,
        }))
    }
}

/// An `InputSticker` but its file, which crosses separately: the file's
/// format, its emoji, mask position and search keywords.
#[derive(Deserialize)]
pub(crate) struct StickerItemArg {
    pub(crate) format: StickerFormat,
    #[serde(default)]
    emoji_list: Vec<String>,
    #[serde(default)]
    mask_position: Option<MaskPositionArg>,
    #[serde(default)]
    keywords: Vec<String>,
}

impl StickerItemArg {
    /// The set item for `document`: the emoji joined, the keywords
    /// comma-separated.
    pub(crate) fn item(
        &self,
        document: tl::enums::InputDocument,
    ) -> CoreResult<tl::enums::InputStickerSetItem> {
        Ok(tl::enums::InputStickerSetItem::Item(
            tl::types::InputStickerSetItem {
                document,
                emoji: self.emoji_list.concat(),
                mask_coords: self
                    .mask_position
                    .as_ref()
                    .map(MaskPositionArg::coords)
                    .transpose()?,
                keywords: (!self.keywords.is_empty()).then(|| self.keywords.join(",")),
            },
        ))
    }
}

/// A set named by its short name.
pub(crate) fn short_name_set(name: String) -> tl::enums::InputStickerSet {
    tl::enums::InputStickerSet::ShortName(tl::types::InputStickerSetShortName { short_name: name })
}

/// The document a sticker's file_id names (any document file_id: an
/// uploaded sticker file's, or a sticker's from a message).
pub(crate) fn sticker_document(file_id: &str) -> CoreResult<tl::enums::InputDocument> {
    let decoded = unpack_sendable_file_id(file_id)?;
    if decoded.is_photo {
        return Err(err_payload(
            "invalid_file_id",
            format!("{file_id} is a photo's file id, not a sticker's"),
        ));
    }
    Ok(tl::enums::InputDocument::Document(
        tl::types::InputDocument {
            id: decoded.id,
            access_hash: decoded.access_hash,
            file_reference: decoded.file_reference,
        },
    ))
}

impl Ctx {
    /// Upload a sticker file of `format` (a local path, bytes or a URL
    /// Telegram fetches) to `owner`'s chat with `messages.uploadMedia`,
    /// and return the document it became.
    pub(crate) async fn upload_sticker(
        &self,
        owner: &tl::enums::InputPeer,
        input: MediaInput,
        format: StickerFormat,
    ) -> CoreResult<tl::types::Document> {
        let (mime_type, name) = format.mime_and_name(&input);
        let media = match input {
            MediaInput::FileId(_) => {
                return Err(err_payload(
                    "config",
                    "a sticker file to upload must be a local path, raw bytes or an HTTP(S) URL",
                ));
            }
            MediaInput::Url(url) => {
                tl::enums::InputMedia::DocumentExternal(tl::types::InputMediaDocumentExternal {
                    spoiler: false,
                    url,
                    ttl_seconds: None,
                    video_cover: None,
                    video_timestamp: None,
                })
            }
            local @ MediaInput::Local(_) => {
                let file = upload_local(&self.client, local, name, "sticker", None).await?;
                tl::enums::InputMedia::UploadedDocument(tl::types::InputMediaUploadedDocument {
                    nosound_video: false,
                    force_file: false,
                    spoiler: false,
                    file,
                    thumb: None,
                    mime_type: mime_type.to_string(),
                    attributes: vec![tl::enums::DocumentAttribute::Filename(
                        tl::types::DocumentAttributeFilename {
                            file_name: name.to_string(),
                        },
                    )],
                    stickers: None,
                    video_cover: None,
                    video_timestamp: None,
                    ttl_seconds: None,
                })
            }
        };
        let reply = self
            .invoke(&tl::functions::messages::UploadMedia {
                business_connection_id: None,
                peer: owner.clone(),
                media,
            })
            .await?;
        match reply {
            tl::enums::MessageMedia::Document(tl::types::MessageMediaDocument {
                document: Some(tl::enums::Document::Document(document)),
                ..
            }) => Ok(document),
            _ => Err(err_payload(
                "media_invalid",
                "the sticker upload replied with no document",
            )),
        }
    }

    /// The document a sticker input stands for: a file_id as is, anything
    /// else uploaded to `owner`'s chat first.
    pub(crate) async fn sticker_input_document(
        &self,
        owner: &tl::enums::InputPeer,
        input: MediaInput,
        format: StickerFormat,
    ) -> CoreResult<tl::enums::InputDocument> {
        if let MediaInput::FileId(file_id) = &input {
            return sticker_document(file_id);
        }
        let document = self.upload_sticker(owner, input, format).await?;
        Ok(tl::enums::InputDocument::Document(
            tl::types::InputDocument {
                id: document.id,
                access_hash: document.access_hash,
                file_reference: document.file_reference,
            },
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn items_join_their_emoji_and_keywords() {
        let arg: StickerItemArg = serde_json::from_value(serde_json::json!({
            "format": "static",
            "emoji_list": ["😺", "🐱"],
            "keywords": ["cat", "meow"],
            "mask_position": {"point": "eyes", "x_shift": 0.5, "y_shift": -1.0, "scale": 2.0},
        }))
        .unwrap();
        assert_eq!(arg.format, StickerFormat::Static);
        let tl::enums::InputStickerSetItem::Item(item) =
            arg.item(tl::enums::InputDocument::Empty).unwrap();
        assert_eq!(item.emoji, "😺🐱");
        assert_eq!(item.keywords.as_deref(), Some("cat,meow"));
        let Some(tl::enums::MaskCoords::Coords(coords)) = item.mask_coords else {
            panic!("no mask coords");
        };
        assert_eq!(
            (coords.n, coords.x, coords.y, coords.zoom),
            (1, 0.5, -1.0, 2.0)
        );
    }

    #[test]
    fn items_without_keywords_or_masks_leave_them_out() {
        let arg: StickerItemArg =
            serde_json::from_value(serde_json::json!({"format": "video", "emoji_list": ["🎬"]}))
                .unwrap();
        let tl::enums::InputStickerSetItem::Item(item) =
            arg.item(tl::enums::InputDocument::Empty).unwrap();
        assert!(item.keywords.is_none() && item.mask_coords.is_none());
        let bad: MaskPositionArg =
            serde_json::from_value(serde_json::json!({"point": "nose"})).unwrap();
        assert!(bad.coords().is_err());
    }

    #[test]
    fn formats_pick_their_mime_type() {
        let png = MediaInput::Local(Payload::Path("a/b.PNG".into()));
        assert_eq!(StickerFormat::Static.mime_and_name(&png).0, "image/png");
        let bytes = MediaInput::Local(Payload::Bytes(Vec::new()));
        assert_eq!(StickerFormat::Static.mime_and_name(&bytes).0, "image/webp");
        assert_eq!(
            StickerFormat::Animated.mime_and_name(&bytes).0,
            "application/x-tgsticker"
        );
        assert_eq!(StickerFormat::Video.mime_and_name(&bytes).0, "video/webm");
        assert!(StickerFormat::parse("gif").is_err());
    }

    #[test]
    fn photo_file_ids_are_no_stickers() {
        let photo = crate::file_id::pack_photo_file_id(1, 2, 2, &[1], "x");
        assert!(sticker_document(&photo).is_err());
        let sticker =
            crate::file_id::pack_document_file_id(crate::file_id::FILE_TYPE_STICKER, 5, 6, 2, &[1]);
        assert!(matches!(
            sticker_document(&sticker).unwrap(),
            tl::enums::InputDocument::Document(tl::types::InputDocument { id: 5, .. })
        ));
    }
}
