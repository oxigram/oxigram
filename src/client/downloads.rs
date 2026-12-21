//! Turning a `file_id` into the `InputFileLocation` grammers downloads from.

use grammers_client::media::Downloadable;
use grammers_tl_types as tl;
use serde_json::Value;

use crate::file_id::unpack_download_file_id;

/// A decoded file_id's location as a grammers `Downloadable`.
pub(crate) struct FileIdDownloadable(tl::enums::InputFileLocation);

impl Downloadable for FileIdDownloadable {
    fn to_raw_input_location(&self) -> Option<tl::enums::InputFileLocation> {
        Some(self.0.clone())
    }
}

/// Build the download location a file_id points at.
pub(crate) fn download_location(file_id: &str) -> Result<FileIdDownloadable, Value> {
    let decoded = unpack_download_file_id(file_id)?;
    let location = if let Some(set) = &decoded.sticker_set {
        tl::enums::InputFileLocation::InputStickerSetThumb(tl::types::InputStickerSetThumb {
            stickerset: tl::enums::InputStickerSet::Id(tl::types::InputStickerSetId {
                id: set.set_id,
                access_hash: set.access_hash,
            }),
            thumb_version: set.thumb_version,
        })
    } else if let Some(source) = &decoded.chat_photo {
        tl::enums::InputFileLocation::InputPeerPhotoFileLocation(
            tl::types::InputPeerPhotoFileLocation {
                big: source.big,
                peer: marked_input_peer(source.chat_id, source.chat_access_hash),
                photo_id: decoded.id,
            },
        )
    } else if crate::file_id::is_secure_file_type(decoded.file_type) {
        tl::enums::InputFileLocation::InputSecureFileLocation(tl::types::InputSecureFileLocation {
            id: decoded.id,
            access_hash: decoded.access_hash,
        })
    } else if decoded.file_type == crate::file_id::FILE_TYPE_PHOTO {
        // Only message photos (and their sizes, packed as PHOTO) live in a
        // photo location; THUMBNAIL ids are a document's thumbnails, and
        // download from the document with the size as `thumb_size`.
        tl::enums::InputFileLocation::InputPhotoFileLocation(tl::types::InputPhotoFileLocation {
            id: decoded.id,
            access_hash: decoded.access_hash,
            file_reference: decoded.file_reference,
            thumb_size: decoded.thumb_size,
        })
    } else {
        tl::enums::InputFileLocation::InputDocumentFileLocation(
            tl::types::InputDocumentFileLocation {
                id: decoded.id,
                access_hash: decoded.access_hash,
                file_reference: decoded.file_reference,
                thumb_size: decoded.thumb_size,
            },
        )
    };
    Ok(FileIdDownloadable(location))
}

/// The input peer of a marked (Bot API) chat id and its access hash.
fn marked_input_peer(chat_id: i64, access_hash: i64) -> tl::enums::InputPeer {
    const CHANNEL_OFFSET: i64 = -1_000_000_000_000;
    if chat_id > 0 {
        tl::enums::InputPeer::User(tl::types::InputPeerUser {
            user_id: chat_id,
            access_hash,
        })
    } else if chat_id > CHANNEL_OFFSET {
        tl::enums::InputPeer::Chat(tl::types::InputPeerChat { chat_id: -chat_id })
    } else {
        tl::enums::InputPeer::Channel(tl::types::InputPeerChannel {
            channel_id: CHANNEL_OFFSET - chat_id,
            access_hash,
        })
    }
}

/// What `download_media` produced: the path written to, or the bytes.
pub(crate) enum DownloadOutcome {
    Path(String),
    Bytes(Vec<u8>),
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn marked_ids_map_to_their_input_peer() {
        assert!(matches!(
            marked_input_peer(42, 7),
            tl::enums::InputPeer::User(tl::types::InputPeerUser {
                user_id: 42,
                access_hash: 7
            })
        ));
        assert!(matches!(
            marked_input_peer(-42, 0),
            tl::enums::InputPeer::Chat(tl::types::InputPeerChat { chat_id: 42 })
        ));
        assert!(matches!(
            marked_input_peer(-1001234567890, 9),
            tl::enums::InputPeer::Channel(tl::types::InputPeerChannel {
                channel_id: 1234567890,
                access_hash: 9
            })
        ));
    }

    #[test]
    fn passport_file_ids_download_from_a_secure_location() {
        let packed = crate::file_id::pack_document_file_id(
            crate::file_id::FILE_TYPE_SECURE,
            31,
            -32,
            2,
            &[],
        );
        let location = download_location(&packed).expect("a location");
        let Some(tl::enums::InputFileLocation::InputSecureFileLocation(location)) =
            location.to_raw_input_location()
        else {
            panic!("a secure file location");
        };
        assert_eq!((location.id, location.access_hash), (31, -32));
    }

    #[test]
    fn photo_ids_download_from_the_photo() {
        let packed = crate::file_id::pack_photo_file_id(11, -12, 2, b"ref", "m");
        let location = download_location(&packed).expect("a location");
        let Some(tl::enums::InputFileLocation::InputPhotoFileLocation(location)) =
            location.to_raw_input_location()
        else {
            panic!("a photo location");
        };
        assert_eq!((location.id, location.access_hash), (11, -12));
        assert_eq!(location.thumb_size, "m");
    }

    #[test]
    fn document_thumbnail_ids_download_from_the_document() {
        let packed = crate::file_id::pack_thumbnail_file_id(
            crate::file_id::FILE_TYPE_THUMBNAIL,
            crate::file_id::FILE_TYPE_THUMBNAIL,
            21,
            -22,
            4,
            b"ref",
            "m",
        );
        let location = download_location(&packed).expect("a location");
        let Some(tl::enums::InputFileLocation::InputDocumentFileLocation(location)) =
            location.to_raw_input_location()
        else {
            panic!("a document location");
        };
        assert_eq!((location.id, location.access_hash), (21, -22));
        assert_eq!(location.file_reference, b"ref");
        assert_eq!(location.thumb_size, "m");
    }

    #[test]
    fn chat_photo_ids_download_from_the_peer_photo() {
        let packed = crate::file_id::pack_chat_photo_file_id(5, 2, -1001234567890, 9, true);
        let location = download_location(&packed).expect("a location");
        let Some(tl::enums::InputFileLocation::InputPeerPhotoFileLocation(location)) =
            location.to_raw_input_location()
        else {
            panic!("a peer photo location");
        };
        assert!(location.big);
        assert_eq!(location.photo_id, 5);
    }

    #[test]
    fn sticker_set_thumbnails_download_from_the_set() {
        let packed = crate::file_id::pack_sticker_set_thumbnail_file_id(7, 8, 2, 3);
        let location = download_location(&packed).expect("a location");
        let Some(tl::enums::InputFileLocation::InputStickerSetThumb(location)) =
            location.to_raw_input_location()
        else {
            panic!("a sticker set thumbnail location");
        };
        assert_eq!(location.thumb_version, 3);
        assert!(matches!(
            location.stickerset,
            tl::enums::InputStickerSet::Id(tl::types::InputStickerSetId {
                id: 7,
                access_hash: 8
            })
        ));
    }
}
