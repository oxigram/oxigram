//! Turning a `file_id` into the `InputFileLocation` grammers downloads from,
//! and downloading whole files, big ones several parts at a time.

use std::collections::VecDeque;
use std::future::Future;

use grammers_client::media::Downloadable;
use grammers_session::Session as _;
use grammers_tl_types as tl;
use serde_json::Value;
use tokio::io::{AsyncWrite, AsyncWriteExt as _};
use tokio::task::JoinHandle;

use crate::client::bridge::{CoreResult, err_payload, invocation_payload};
use crate::client::context::Ctx;
use crate::file_id::unpack_download_file_id;

/// The bytes one download request asks for, the most Telegram allows.
const PART_SIZE: usize = 512 * 1024;
/// Files above this size download several parts at a time.
const BIG_FILE_SIZE: u64 = 10 * 1024 * 1024;
/// How many parts of a big file are requested at once.
const PARALLEL_PARTS: usize = 4;

/// A decoded file_id's location as a grammers `Downloadable`.
#[derive(Clone)]
pub(crate) struct FileIdDownloadable {
    location: tl::enums::InputFileLocation,
    /// Where the file is kept; without it every request goes to the home DC
    /// first, to be redirected from there.
    dc_id: Option<i32>,
}

impl Downloadable for FileIdDownloadable {
    fn to_raw_input_location(&self) -> Option<tl::enums::InputFileLocation> {
        Some(self.location.clone())
    }

    fn dc_id(&self) -> Option<i32> {
        self.dc_id
    }
}

impl Ctx {
    /// The download location a file_id points at, in the DC it names when
    /// that is one the session can connect to.
    pub(crate) fn downloadable(&self, file_id: &str) -> CoreResult<FileIdDownloadable> {
        let mut downloadable = download_location(file_id)?;
        downloadable.dc_id = downloadable
            .dc_id
            .filter(|&dc_id| matches!(self.session.dc_option(dc_id), Ok(Some(_))));
        Ok(downloadable)
    }

    /// Download a whole file into `out`. `size` is what the caller believes
    /// the file's size to be (see [`download_parts`]).
    pub(crate) async fn download_to<W: AsyncWrite + Unpin>(
        &self,
        downloadable: &FileIdDownloadable,
        size: Option<u64>,
        out: &mut W,
    ) -> CoreResult<()> {
        let fetch = |index: i32| {
            let client = self.client.clone();
            let downloadable = downloadable.clone();
            async move {
                client
                    .iter_download(&downloadable)
                    .skip_chunks(index)
                    .next()
                    .await
                    .map(Option::unwrap_or_default)
                    .map_err(|e| invocation_payload(&e))
            }
        };
        download_parts(fetch, size, out).await
    }
}

/// The parts being fetched, in file order; those left are cancelled when
/// this is dropped.
#[derive(Default)]
struct Fetching(VecDeque<JoinHandle<CoreResult<Vec<u8>>>>);

impl Drop for Fetching {
    fn drop(&mut self) {
        for task in &self.0 {
            task.abort();
        }
    }
}

/// Write the parts `fetch` returns to `out`, in order, up to the first one
/// that is not full. A file known to be big has several parts fetched at
/// once; `size` decides only that, so a wrong one costs time, not content.
async fn download_parts<F, Fut, W>(fetch: F, size: Option<u64>, out: &mut W) -> CoreResult<()>
where
    F: Fn(i32) -> Fut,
    Fut: Future<Output = CoreResult<Vec<u8>>> + Send + 'static,
    W: AsyncWrite + Unpin,
{
    let size = size.unwrap_or(0);
    let window = if size > BIG_FILE_SIZE {
        PARALLEL_PARTS
    } else {
        1
    };
    let write_error = |e: std::io::Error| err_payload("io", e.to_string());
    let mut fetching = Fetching::default();
    let mut next = 0;
    loop {
        // Ahead of the part waited for, only parts the file should have.
        while fetching.0.is_empty()
            || (fetching.0.len() < window && next as u64 * (PART_SIZE as u64) < size)
        {
            fetching.0.push_back(tokio::spawn(fetch(next)));
            next += 1;
        }
        let task = fetching.0.front_mut().expect("a part is being fetched");
        let part = task
            .await
            .map_err(|e| err_payload("other", format!("the download failed: {e}")))??;
        fetching.0.pop_front();
        out.write_all(&part).await.map_err(write_error)?;
        if part.len() < PART_SIZE {
            break;
        }
    }
    // A tokio file finishes its last write in the background otherwise.
    out.flush().await.map_err(write_error)
}

/// Build the download location a file_id points at.
fn download_location(file_id: &str) -> Result<FileIdDownloadable, Value> {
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
    Ok(FileIdDownloadable {
        location,
        dc_id: Some(decoded.dc_id),
    })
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
    use std::sync::Arc;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::time::Duration;

    use super::*;

    /// Downloads `file` through `download_parts` told that it holds `size`
    /// bytes: what was written, how many requests that took and how many
    /// were under way at most.
    fn download(file: Vec<u8>, size: Option<u64>) -> (Vec<u8>, usize, usize) {
        let file = Arc::new(file);
        let requests = Arc::new(AtomicUsize::new(0));
        let running = Arc::new(AtomicUsize::new(0));
        let most = Arc::new(AtomicUsize::new(0));
        let fetch = |index: i32| {
            let (file, requests) = (Arc::clone(&file), Arc::clone(&requests));
            let (running, most) = (Arc::clone(&running), Arc::clone(&most));
            async move {
                requests.fetch_add(1, Ordering::SeqCst);
                most.fetch_max(running.fetch_add(1, Ordering::SeqCst) + 1, Ordering::SeqCst);
                // the later parts of a window arrive first
                tokio::time::sleep(Duration::from_millis(8 - 2 * (index as u64 % 4))).await;
                running.fetch_sub(1, Ordering::SeqCst);
                let start = (index as usize * PART_SIZE).min(file.len());
                let end = (start + PART_SIZE).min(file.len());
                Ok(file[start..end].to_vec())
            }
        };
        let mut out = Vec::new();
        crate::runtime::runtime()
            .block_on(download_parts(fetch, size, &mut out))
            .unwrap();
        (
            out,
            requests.load(Ordering::SeqCst),
            most.load(Ordering::SeqCst),
        )
    }

    /// `parts` full parts, each filled with its own number, and `tail` bytes.
    fn file_of(parts: usize, tail: usize) -> Vec<u8> {
        (0..parts * PART_SIZE + tail)
            .map(|at| (at / PART_SIZE) as u8 + 1)
            .collect()
    }

    #[test]
    fn big_files_download_in_order_several_parts_at_once() {
        let file = file_of(24, 100);
        let (out, requests, most) = download(file.clone(), Some(file.len() as u64));
        assert!(out == file);
        assert_eq!(requests, 25);
        assert_eq!(most, PARALLEL_PARTS);
    }

    #[test]
    fn small_and_unsized_files_download_one_part_at_a_time() {
        let file = file_of(2, 0);
        for size in [Some(file.len() as u64), None, Some(0)] {
            let (out, requests, most) = download(file.clone(), size);
            assert!(out == file);
            // the last, empty part tells that the file ended
            assert_eq!((requests, most), (3, 1));
        }
        assert_eq!(download(Vec::new(), None), (Vec::new(), 1, 1));
    }

    #[test]
    fn a_wrong_size_does_not_change_what_is_downloaded() {
        let file = file_of(22, 7);
        for size in [BIG_FILE_SIZE + 1, 100 * BIG_FILE_SIZE] {
            assert!(download(file.clone(), Some(size)).0 == file);
        }
    }

    #[test]
    fn a_failed_part_fails_the_download() {
        let fetch = |index: i32| async move {
            if index == 2 {
                Err(err_payload("io", "no luck"))
            } else {
                Ok(vec![0; PART_SIZE])
            }
        };
        let mut out = Vec::new();
        let result = crate::runtime::runtime().block_on(download_parts(
            fetch,
            Some(2 * BIG_FILE_SIZE),
            &mut out,
        ));
        assert_eq!(result.unwrap_err()["message"], "no luck");
        assert_eq!(out.len(), 2 * PART_SIZE);
    }

    #[test]
    fn file_ids_download_from_the_dc_they_name() {
        let packed =
            crate::file_id::pack_document_file_id(crate::file_id::FILE_TYPE_VIDEO, 1, 2, 4, b"ref");
        assert_eq!(download_location(&packed).unwrap().dc_id(), Some(4));
    }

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
