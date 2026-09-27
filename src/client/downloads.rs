//! The download tiers (DESIGN.md §2.3): a packed `file_id` becomes the raw
//! `InputFileLocation` grammers' streaming iterator downloads from.

use grammers_client::media::Downloadable;
use grammers_tl_types as tl;
use serde_json::Value;

use crate::file_id::unpack_download_file_id;

/// A file_id's download location as a grammers `Downloadable` — the stateless
/// way `download_media(file_id)` reaches the bytes, exactly the detour
/// Pyrogram's downloader takes through `FileId.decode`.
pub(crate) struct FileIdDownloadable(tl::enums::InputFileLocation);

impl Downloadable for FileIdDownloadable {
    fn to_raw_input_location(&self) -> Option<tl::enums::InputFileLocation> {
        Some(self.0.clone())
    }
}

/// Build the download location a file_id points at.
pub(crate) fn download_location(file_id: &str) -> Result<FileIdDownloadable, Value> {
    let decoded = unpack_download_file_id(file_id)?;
    let location = if crate::file_id::is_photo_file_type(decoded.file_type) {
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

/// The `DownloadOutcome` of `download_media`: a path written to disk, or
/// the bytes themselves.
pub(crate) enum DownloadOutcome {
    Path(String),
    Bytes(Vec<u8>),
}
