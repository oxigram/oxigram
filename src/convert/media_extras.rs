//! Media details past Pyrogram 2.0.106: a video message's cover, start
//! timestamp and other qualities, live photos and live locations.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{FILE_TYPE_VIDEO, pack_document_file_id, pack_document_unique_id};

use super::*;

pub(crate) const MEDIA_KIND_LIVE_PHOTO: &str = "live_photo";

/// A `messageMediaGeoLive` as schema `location`: the point, plus the
/// `live_period` it is shared for (which tells it from a static location),
/// the `heading` and the `proximity_alert_radius`. Null when the point is
/// empty.
pub(crate) fn live_location_json(media: &tl::types::MessageMediaGeoLive) -> Value {
    let mut value = location_media_json(&media.geo);
    if let Value::Object(map) = &mut value {
        map.insert("live_period".into(), json!(media.period));
        map.insert("heading".into(), json!(media.heading));
        map.insert(
            "proximity_alert_radius".into(),
            json!(media.proximity_notification_radius),
        );
    }
    value
}

/// A live photo (`messageMediaPhoto` with `live_photo` set) as schema
/// `live_photo`, the Bot API's `LivePhoto`: the still `photo` and, flat
/// beside it, the short video's file. `None` for a plain photo, or when
/// the photo or the video is missing.
pub(crate) fn live_photo_json(media: &tl::types::MessageMediaPhoto) -> Option<Value> {
    if !media.live_photo {
        return None;
    }
    let photo = photo_media_json(media)?;
    let Some(tl::enums::Document::Document(doc)) = &media.video else {
        return None;
    };
    let parts = document_parts(doc);
    let (duration, w, h) = parts
        .video
        .map(|v| (v.duration as i64, v.w, v.h))
        .unwrap_or((0, 0, 0));
    let mut map = document_common_json(&parts, FILE_TYPE_VIDEO);
    map.insert("photo".into(), photo);
    map.insert("duration".into(), json!(duration));
    map.insert("width".into(), json!(w));
    map.insert("height".into(), json!(h));
    Some(Value::Object(map))
}

/// What a video message adds to its video (past Pyrogram 2.0.106): the
/// message's own `cover` photo and `start_timestamp`, and the `qualities`
/// its other encodings offer (the Bot API's `VideoQuality`).
pub(crate) fn video_message_fields(
    media: &tl::types::MessageMediaDocument,
) -> serde_json::Map<String, Value> {
    let cover = match &media.video_cover {
        Some(tl::enums::Photo::Photo(photo)) => photo_json_from_photo(photo, None),
        _ => None,
    };
    let qualities: Vec<Value> = media
        .alt_documents
        .iter()
        .flatten()
        .filter_map(|document| {
            let tl::enums::Document::Document(doc) = document else {
                return None;
            };
            let parts = document_parts(doc);
            let video = parts.video?;
            Some(versioned(json!({
                "file_id": pack_document_file_id(
                    FILE_TYPE_VIDEO,
                    doc.id,
                    doc.access_hash,
                    doc.dc_id,
                    &doc.file_reference,
                ),
                "file_unique_id": pack_document_unique_id(doc.id),
                "width": video.w,
                "height": video.h,
                "codec": video.video_codec,
                "file_size": doc.size,
            })))
        })
        .collect();
    let mut fields = serde_json::Map::new();
    fields.insert("cover".into(), json!(cover));
    fields.insert("start_timestamp".into(), json!(media.video_timestamp));
    fields.insert(
        "qualities".into(),
        json!((!qualities.is_empty()).then_some(qualities)),
    );
    fields
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::tests::{tl_document, tl_photo_media, video_attribute};

    fn video_media() -> tl::types::MessageMediaDocument {
        match tl_document(vec![video_attribute()]) {
            tl::enums::MessageMedia::Document(d) => d,
            _ => unreachable!(),
        }
    }

    #[test]
    fn video_cover_start_timestamp_and_qualities() {
        let mut media = video_media();
        let plain = media_object_fields(
            Some(&tl::enums::MessageMedia::Document(media.clone())),
            &[],
            &[],
        );
        assert_eq!(plain["video"]["cover"], Value::Null);
        assert_eq!(plain["video"]["start_timestamp"], Value::Null);
        assert_eq!(plain["video"]["qualities"], Value::Null);

        media.video_cover = tl_photo_media().photo;
        media.video_timestamp = Some(12);
        let mut alt = match tl_document(vec![tl::enums::DocumentAttribute::Video(
            tl::types::DocumentAttributeVideo {
                round_message: false,
                supports_streaming: true,
                nosound: false,
                duration: 61.0,
                w: 640,
                h: 360,
                preload_prefix_size: None,
                video_start_ts: None,
                video_codec: Some("h265".into()),
            },
        )]) {
            tl::enums::MessageMedia::Document(d) => d.document.unwrap(),
            _ => unreachable!(),
        };
        if let tl::enums::Document::Document(doc) = &mut alt {
            doc.id = 77;
            doc.size = 1000;
        }
        // A document without a Video attribute is no quality.
        let not_video = match tl_document(vec![]) {
            tl::enums::MessageMedia::Document(d) => d.document.unwrap(),
            _ => unreachable!(),
        };
        media.alt_documents = Some(vec![alt, not_video]);

        let fields = media_object_fields(Some(&tl::enums::MessageMedia::Document(media)), &[], &[]);
        assert_eq!(fields["media"], "video");
        let video = &fields["video"];
        assert!(video["cover"]["file_id"].is_string());
        assert_eq!(video["cover"]["width"], 1280);
        assert_eq!(video["start_timestamp"], 12);
        let qualities = video["qualities"].as_array().unwrap();
        assert_eq!(qualities.len(), 1);
        assert_eq!(qualities[0]["width"], 640);
        assert_eq!(qualities[0]["height"], 360);
        assert_eq!(qualities[0]["codec"], "h265");
        assert_eq!(qualities[0]["file_size"], 1000);
        assert_eq!(
            qualities[0]["file_unique_id"],
            json!(pack_document_unique_id(77))
        );
        assert_ne!(qualities[0]["file_id"], video["file_id"]);
    }

    fn live_photo_media() -> tl::types::MessageMediaPhoto {
        tl::types::MessageMediaPhoto {
            live_photo: true,
            video: video_media().document,
            ..tl_photo_media()
        }
    }

    #[test]
    fn live_photo_keeps_its_still_in_photo() {
        let fields = media_object_fields(
            Some(&tl::enums::MessageMedia::Photo(live_photo_media())),
            &[],
            &[],
        );
        assert_eq!(fields["media"], MEDIA_KIND_LIVE_PHOTO);
        let live = &fields["live_photo"];
        assert_eq!(fields["photo"], live["photo"]);
        assert!(fields["photo"]["file_id"].is_string());
        assert_eq!(live["duration"], 61);
        assert_eq!(
            (live["width"].clone(), live["height"].clone()),
            (json!(1280), json!(720))
        );
        assert_eq!(live["mime_type"], "video/mp4");
        assert_eq!(live["file_size"], 4200);
        assert_ne!(live["file_id"], fields["photo"]["file_id"]);

        // The flag without the video, or the video without the flag: a photo.
        for media in [
            tl::types::MessageMediaPhoto {
                video: None,
                ..live_photo_media()
            },
            tl::types::MessageMediaPhoto {
                live_photo: false,
                ..live_photo_media()
            },
        ] {
            let fields =
                media_object_fields(Some(&tl::enums::MessageMedia::Photo(media)), &[], &[]);
            assert_eq!(fields["media"], MEDIA_KIND_PHOTO);
            assert_eq!(fields["live_photo"], Value::Null);
        }
    }

    #[test]
    fn paid_live_photo() {
        let media = tl::types::MessageMediaPaidMedia {
            stars_amount: 5,
            extended_media: vec![tl::enums::MessageExtendedMedia::Media(Box::new(
                tl::types::MessageExtendedMedia {
                    media: tl::enums::MessageMedia::Photo(live_photo_media()),
                },
            ))],
        };
        let value = payments::paid_media_json(&media);
        assert_eq!(value["paid_media"][0]["type"], "live_photo");
        assert_eq!(value["paid_media"][0]["live_photo"]["duration"], 61);
    }

    #[test]
    fn live_location() {
        let geo = tl::enums::GeoPoint::Point(tl::types::GeoPoint {
            long: -51.2,
            lat: -30.0,
            access_hash: 1,
            accuracy_radius: Some(15),
        });
        let media = tl::types::MessageMediaGeoLive {
            geo: geo.clone(),
            heading: Some(90),
            period: 900,
            proximity_notification_radius: Some(100),
        };
        let fields = media_object_fields(Some(&tl::enums::MessageMedia::GeoLive(media)), &[], &[]);
        assert_eq!(fields["media"], MEDIA_KIND_LOCATION);
        let location = &fields["location"];
        assert_eq!(location["latitude"], -30.0);
        assert_eq!(location["horizontal_accuracy"], 15);
        assert_eq!(location["live_period"], 900);
        assert_eq!(location["heading"], 90);
        assert_eq!(location["proximity_alert_radius"], 100);

        // A static location has no live fields.
        let media = tl::types::MessageMediaGeo { geo };
        let fields = media_object_fields(Some(&tl::enums::MessageMedia::Geo(media)), &[], &[]);
        assert_eq!(fields["location"]["horizontal_accuracy"], 15);
        assert!(fields["location"].get("live_period").is_none());
    }
}
