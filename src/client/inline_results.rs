//! Inline query results from the descriptors the Python layer writes (see
//! `oxigram/types/inline_results.py`): the result, the web documents it
//! shows and the message picking it sends.

use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::Value;

use crate::client::bridge::{config_err, err_payload, CoreResult};
use crate::client::markup::reply_markup_from_json;
use crate::client::messaging::entities_from_json;
use crate::file_id::unpack_sendable_file_id;

/// A result descriptor with the parts parsed while holding the GIL: its
/// send-message entities and inline keyboard.
pub(crate) struct ResultSpec {
    pub(crate) item: Value,
    pub(crate) entities: Vec<tl::enums::MessageEntity>,
    pub(crate) reply_markup: Option<tl::enums::ReplyMarkup>,
}

impl ResultSpec {
    pub(crate) fn parse(item: Value) -> PyResult<Self> {
        let message = &item["send_message"];
        let entities = match message.get("entities") {
            Some(list) if !list.is_null() => entities_from_json(Some(&list.to_string()))?,
            _ => Vec::new(),
        };
        let reply_markup = match message.get("reply_markup") {
            Some(markup) if !markup.is_null() => reply_markup_from_json(Some(&markup.to_string()))?,
            _ => None,
        };
        if !item["kind"].is_string() {
            return Err(config_err("an inline result descriptor needs a kind"));
        }
        Ok(Self {
            item,
            entities,
            reply_markup,
        })
    }
}

fn text(value: &Value, key: &str) -> String {
    value[key].as_str().unwrap_or_default().to_string()
}

fn optional_text(value: &Value, key: &str) -> Option<String> {
    value[key].as_str().map(str::to_string)
}

fn int(value: &Value, key: &str) -> Option<i32> {
    value[key].as_i64().map(|n| n as i32)
}

fn geo_point(value: &Value) -> tl::enums::InputGeoPoint {
    tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
        lat: value["latitude"].as_f64().unwrap_or_default(),
        long: value["longitude"].as_f64().unwrap_or_default(),
        accuracy_radius: None,
    })
}

/// A web document Telegram fetches itself, with its size, video or audio
/// attributes.
fn web_document(value: &Value) -> Option<tl::enums::InputWebDocument> {
    let url = value["url"].as_str()?.to_string();
    let attributes = value["attributes"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|attribute| {
            let number = |key: &str| attribute[key].as_i64().unwrap_or_default();
            Some(match attribute["kind"].as_str()? {
                "image_size" => {
                    tl::enums::DocumentAttribute::ImageSize(tl::types::DocumentAttributeImageSize {
                        w: number("w") as i32,
                        h: number("h") as i32,
                    })
                }
                "video" => tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
                    round_message: false,
                    supports_streaming: false,
                    nosound: false,
                    duration: number("duration") as f64,
                    w: number("w") as i32,
                    h: number("h") as i32,
                    preload_prefix_size: None,
                    video_start_ts: None,
                    video_codec: None,
                }),
                "audio" => tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
                    voice: false,
                    duration: number("duration") as i32,
                    title: optional_text(attribute, "title"),
                    performer: optional_text(attribute, "performer"),
                    waveform: None,
                }),
                _ => return None,
            })
        })
        .collect();
    Some(tl::enums::InputWebDocument::Document(
        tl::types::InputWebDocument {
            url,
            size: 0,
            mime_type: text(value, "mime_type"),
            attributes,
        },
    ))
}

/// What picking the result sends.
fn send_message(
    message: &Value,
    entities: Option<Vec<tl::enums::MessageEntity>>,
    reply_markup: Option<tl::enums::ReplyMarkup>,
) -> CoreResult<tl::enums::InputBotInlineMessage> {
    use tl::enums::InputBotInlineMessage as M;
    Ok(match message["kind"].as_str().unwrap_or("auto") {
        "auto" => M::MediaAuto(tl::types::InputBotInlineMessageMediaAuto {
            invert_media: false,
            message: text(message, "message"),
            entities,
            reply_markup,
        }),
        "text" => M::Text(tl::types::InputBotInlineMessageText {
            no_webpage: message["no_webpage"].as_bool().unwrap_or(false),
            invert_media: false,
            message: text(message, "message"),
            entities,
            reply_markup,
        }),
        "geo" => M::MediaGeo(tl::types::InputBotInlineMessageMediaGeo {
            geo_point: geo_point(message),
            heading: int(message, "heading"),
            period: int(message, "period"),
            proximity_notification_radius: int(message, "proximity_notification_radius"),
            reply_markup,
        }),
        "venue" => M::MediaVenue(tl::types::InputBotInlineMessageMediaVenue {
            geo_point: geo_point(message),
            title: text(message, "title"),
            address: text(message, "address"),
            provider: text(message, "provider"),
            venue_id: text(message, "venue_id"),
            venue_type: text(message, "venue_type"),
            reply_markup,
        }),
        "contact" => M::MediaContact(tl::types::InputBotInlineMessageMediaContact {
            phone_number: text(message, "phone_number"),
            first_name: text(message, "first_name"),
            last_name: text(message, "last_name"),
            vcard: text(message, "vcard"),
            reply_markup,
        }),
        other => {
            return Err(err_payload(
                "config",
                format!("unknown inline message kind {other:?}"),
            ))
        }
    })
}

/// The wire result a descriptor describes; `entities` are the send
/// message's, already resolved.
pub(crate) fn inline_result(
    item: &Value,
    entities: Option<Vec<tl::enums::MessageEntity>>,
    reply_markup: Option<tl::enums::ReplyMarkup>,
) -> CoreResult<tl::enums::InputBotInlineResult> {
    let id = text(item, "id");
    let r#type = text(item, "type");
    let send_message = send_message(&item["send_message"], entities, reply_markup)?;
    Ok(match item["kind"].as_str().unwrap_or_default() {
        "result" => tl::enums::InputBotInlineResult::Result(tl::types::InputBotInlineResult {
            id,
            r#type,
            title: optional_text(item, "title"),
            description: optional_text(item, "description"),
            url: optional_text(item, "url"),
            thumb: web_document(&item["thumb"]),
            content: web_document(&item["content"]),
            send_message,
        }),
        kind @ ("photo" | "document") => {
            let file = unpack_sendable_file_id(item["file_id"].as_str().unwrap_or_default())?;
            if kind == "photo" {
                tl::enums::InputBotInlineResult::Photo(tl::types::InputBotInlineResultPhoto {
                    id,
                    r#type,
                    photo: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                        id: file.id,
                        access_hash: file.access_hash,
                        file_reference: file.file_reference,
                    }),
                    send_message,
                })
            } else {
                tl::enums::InputBotInlineResult::Document(tl::types::InputBotInlineResultDocument {
                    id,
                    r#type,
                    title: optional_text(item, "title"),
                    description: optional_text(item, "description"),
                    document: tl::enums::InputDocument::Document(tl::types::InputDocument {
                        id: file.id,
                        access_hash: file.access_hash,
                        file_reference: file.file_reference,
                    }),
                    send_message,
                })
            }
        }
        other => {
            return Err(err_payload(
                "config",
                format!("unknown inline result kind {other:?}"),
            ))
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::file_id::pack_photo_file_id;
    use serde_json::json;

    #[test]
    fn a_url_photo_result_carries_its_web_documents_and_caption() {
        let item = json!({
            "kind": "result", "id": "r1", "type": "photo", "title": "T",
            "thumb": {"url": "https://x/t.jpg", "mime_type": "image/jpeg", "attributes": []},
            "content": {"url": "https://x/p.jpg", "mime_type": "image/jpeg",
                        "attributes": [{"kind": "image_size", "w": 10, "h": 20}]},
            "send_message": {"kind": "auto", "message": "cap"},
        });
        let tl::enums::InputBotInlineResult::Result(result) =
            inline_result(&item, None, None).unwrap()
        else {
            panic!("a plain result");
        };
        assert_eq!(
            (result.id.as_str(), result.r#type.as_str()),
            ("r1", "photo")
        );
        let Some(tl::enums::InputWebDocument::Document(content)) = result.content else {
            panic!("content");
        };
        assert_eq!(content.url, "https://x/p.jpg");
        assert!(matches!(
            content.attributes[0],
            tl::enums::DocumentAttribute::ImageSize(tl::types::DocumentAttributeImageSize {
                w: 10,
                h: 20
            })
        ));
        let tl::enums::InputBotInlineMessage::MediaAuto(message) = result.send_message else {
            panic!("a captioned media message");
        };
        assert_eq!(message.message, "cap");
    }

    #[test]
    fn cached_results_unpack_their_file_id() {
        let file_id = pack_photo_file_id(11, -12, 2, b"ref", "w");
        let item = json!({
            "kind": "photo", "id": "r2", "type": "photo", "file_id": file_id,
            "send_message": {"kind": "text", "message": "hi", "no_webpage": true},
        });
        let tl::enums::InputBotInlineResult::Photo(result) =
            inline_result(&item, None, None).unwrap()
        else {
            panic!("a photo result");
        };
        let tl::enums::InputPhoto::Photo(photo) = result.photo else {
            panic!("an input photo");
        };
        assert_eq!((photo.id, photo.access_hash), (11, -12));
        assert!(matches!(
            result.send_message,
            tl::enums::InputBotInlineMessage::Text(tl::types::InputBotInlineMessageText {
                no_webpage: true,
                ..
            })
        ));
    }

    #[test]
    fn location_venue_and_contact_messages() {
        let geo = json!({"kind": "geo", "latitude": 1.5, "longitude": 2.5, "period": 60});
        assert!(matches!(
            send_message(&geo, None, None).unwrap(),
            tl::enums::InputBotInlineMessage::MediaGeo(tl::types::InputBotInlineMessageMediaGeo {
                period: Some(60),
                ..
            })
        ));
        let venue = json!({"kind": "venue", "latitude": 1.0, "longitude": 2.0,
                           "title": "V", "address": "A", "provider": "foursquare"});
        let tl::enums::InputBotInlineMessage::MediaVenue(venue) =
            send_message(&venue, None, None).unwrap()
        else {
            panic!("a venue");
        };
        assert_eq!(venue.provider, "foursquare");
        let contact = json!({"kind": "contact", "phone_number": "1", "first_name": "F"});
        assert!(matches!(
            send_message(&contact, None, None).unwrap(),
            tl::enums::InputBotInlineMessage::MediaContact(_)
        ));
        assert!(send_message(&json!({"kind": "game"}), None, None).is_err());
        assert!(inline_result(&json!({"kind": "nope", "send_message": {}}), None, None).is_err());
    }
}
