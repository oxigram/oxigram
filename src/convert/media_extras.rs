//! Media details past Pyrogram 2.0.106: a video message's cover, start
//! timestamp and other qualities.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{FILE_TYPE_VIDEO, pack_document_file_id, pack_document_unique_id};

use super::*;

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
}
