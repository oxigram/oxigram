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

/// What `download_media` produced: the path written to, or the bytes.
pub(crate) enum DownloadOutcome {
    Path(String),
    Bytes(Vec<u8>),
}
