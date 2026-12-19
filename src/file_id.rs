//! The Bot API `file_id` wire format — the packing Pyrogram 2.0.106 produces
//! and TDLib's file manager defines (`td/telegram/files/FileLocation.hpp`,
//! `FileManager.cpp`): a binary record of the file's identity, run-length
//! encoded over zero bytes, then URL-safe base64 without padding.
//!
//! Pure byte arithmetic, no client state — pinned by golden vectors computed
//! from the spec (see the tests).

use serde_json::Value;

use crate::client::bridge::err_payload;

// Pyrogram's `FileType` values, shared with TDLib's `FileType`.
pub(crate) const FILE_TYPE_PHOTO: i32 = 2;

// The document family — every non-photo file id uses the same packed layout,
// distinguished only by this type byte (Pyrogram's `DOCUMENT_TYPES`).
pub(crate) const FILE_TYPE_THUMBNAIL: i32 = 0; // also Pyrogram's packed type for thumbnail file ids
pub(crate) const FILE_TYPE_VOICE: i32 = 3;
pub(crate) const FILE_TYPE_VIDEO: i32 = 4;
pub(crate) const FILE_TYPE_DOCUMENT: i32 = 5;
pub(crate) const FILE_TYPE_STICKER: i32 = 8;
pub(crate) const FILE_TYPE_AUDIO: i32 = 9;
pub(crate) const FILE_TYPE_ANIMATION: i32 = 10;
pub(crate) const FILE_TYPE_VIDEO_NOTE: i32 = 13;

// Pyrogram's `FileType` names, for its exact type-mismatch error text.
fn file_type_name(file_type: i32) -> Option<&'static str> {
    Some(match file_type {
        0 => "THUMBNAIL",
        1 => "CHAT_PHOTO",
        FILE_TYPE_PHOTO => "PHOTO",
        FILE_TYPE_VOICE => "VOICE",
        FILE_TYPE_VIDEO => "VIDEO",
        FILE_TYPE_DOCUMENT => "DOCUMENT",
        6 => "ENCRYPTED",
        7 => "TEMP",
        FILE_TYPE_STICKER => "STICKER",
        FILE_TYPE_AUDIO => "AUDIO",
        FILE_TYPE_ANIMATION => "ANIMATION",
        11 => "ENCRYPTED_THUMBNAIL",
        12 => "WALLPAPER",
        FILE_TYPE_VIDEO_NOTE => "VIDEO_NOTE",
        14 => "SECURE_RAW",
        15 => "SECURE",
        16 => "BACKGROUND",
        17 => "DOCUMENT_AS_FILE",
        _ => return None,
    })
}

/// True for the file types Pyrogram groups as `PHOTO_TYPES` — the ids that
/// carry the photo-specific location fields (volume, thumbnail source, …).
pub(crate) fn is_photo_file_type(file_type: i32) -> bool {
    matches!(file_type, 0 | 1 | FILE_TYPE_PHOTO | 11 | 12)
}

// The 4 bytes allocated for the file type also carry two flags (TDLib's
// `WEB_LOCATION_FLAG` / `FILE_REFERENCE_FLAG`).
const WEB_LOCATION_FLAG: i32 = 1 << 24;
const FILE_REFERENCE_FLAG: i32 = 1 << 25;

// Pyrogram's `ThumbnailSource` values.
const THUMBNAIL_SOURCE_THUMBNAIL: i32 = 1;

// Pyrogram file_id v4: `[sub_version, 4]` trailing bytes (30 is Pyrogram
// 2.0.106's MINOR; TDLib bumps its own sub-version over time).
const FILE_ID_MINOR: u8 = 30;
const FILE_ID_MAJOR: u8 = 4;

// Pyrogram's `FileUniqueType` values.
const FILE_UNIQUE_TYPE_DOCUMENT: i32 = 2;

// ---------------------------------------------------------------------------
// Primitives

/// TDLib's `zero_encode`: runs of zero bytes collapse into `00 <count>`.
fn rle_encode(input: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(input.len());
    let mut zeros = 0usize;
    for &b in input {
        if b == 0 {
            zeros += 1;
        } else {
            if zeros > 0 {
                out.push(0);
                out.push(zeros as u8);
                zeros = 0;
            }
            out.push(b);
        }
    }
    if zeros > 0 {
        out.push(0);
        out.push(zeros as u8);
    }
    out
}

/// The inverse of [`rle_encode`] (TDLib's `zero_decode`).
fn rle_decode(input: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(input.len());
    let mut zeros = false;
    for &b in input {
        if b == 0 {
            zeros = true;
        } else if zeros {
            out.extend(std::iter::repeat_n(0u8, b as usize));
            zeros = false;
        } else {
            out.push(b);
        }
    }
    out
}

/// URL-safe base64 without padding (the alphabet `A-Za-z0-9-_`).
pub(crate) fn b64_urlsafe_encode(data: &[u8]) -> String {
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let mut out = String::with_capacity(data.len().div_ceil(3) * 4);
    for chunk in data.chunks(3) {
        let n = (u32::from(chunk[0]) << 16)
            | (chunk.get(1).map_or(0, |b| u32::from(*b)) << 8)
            | chunk.get(2).map_or(0, |b| u32::from(*b));
        out.push(ALPHABET[(n >> 18 & 63) as usize] as char);
        out.push(ALPHABET[(n >> 12 & 63) as usize] as char);
        if chunk.len() > 1 {
            out.push(ALPHABET[(n >> 6 & 63) as usize] as char);
        }
        if chunk.len() > 2 {
            out.push(ALPHABET[(n & 63) as usize] as char);
        }
    }
    out
}

/// The inverse of [`b64_urlsafe_encode`] (accepting the missing padding).
pub(crate) fn b64_urlsafe_decode(text: &str) -> Option<Vec<u8>> {
    const VALUES: &[i8; 256] = &{
        let mut table = [-1i8; 256];
        let alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
        let mut i = 0;
        while i < 64 {
            table[alphabet[i] as usize] = i as i8;
            i += 1;
        }
        table
    };

    let mut out = Vec::with_capacity(text.len() * 3 / 4);
    let mut acc: u32 = 0;
    let mut bits = 0u32;
    for &b in text.as_bytes() {
        let value = VALUES[b as usize];
        if value < 0 {
            return None;
        }
        acc = acc << 6 | value as u32;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            out.push((acc >> bits) as u8);
        }
    }
    Some(out)
}

/// TL `bytes` serialization (Pyrogram's raw-core `Bytes`, TDLib's string
/// store): length, payload, then padding up to a multiple of 4.
fn tl_write_bytes(value: &[u8], out: &mut Vec<u8>) {
    let length = value.len();
    if length <= 253 {
        out.push(length as u8);
        out.extend_from_slice(value);
        out.extend(std::iter::repeat_n(
            0,
            (length + 1).next_multiple_of(4) - (length + 1),
        ));
    } else {
        out.push(254);
        out.extend_from_slice(&(length as u32).to_le_bytes()[..3]);
        out.extend_from_slice(value);
        out.extend(std::iter::repeat_n(0, length.next_multiple_of(4) - length));
    }
}

/// Read a TL `bytes` at `offset`, returning it and advancing past its
/// padding; `None` marks a truncated buffer.
fn tl_read_bytes(data: &[u8], offset: &mut usize) -> Option<Vec<u8>> {
    // The length prefix is one byte, or `254` + a 3-byte little-endian run.
    let length_byte = *data.get(*offset)?;
    let (length, prefix, padding) = if length_byte <= 253 {
        (
            length_byte as usize,
            1,
            (-(length_byte as i32 + 1)).rem_euclid(4) as usize,
        )
    } else {
        let length = u32::from_le_bytes([
            *data.get(*offset + 1)?,
            *data.get(*offset + 2)?,
            *data.get(*offset + 3)?,
            0,
        ]) as usize;
        (length, 4, (-(length as i32)).rem_euclid(4) as usize)
    };
    let data_start = *offset + prefix;
    let value = data.get(data_start..data_start + length)?.to_vec();
    *offset = data_start + length + padding;
    Some(value)
}

// ---------------------------------------------------------------------------
// file_id (photos)

/// A photo `file_id` exactly the way Pyrogram 2.0.106 packs one
/// (`Photo._parse` → `FileId` with `thumbnail_source = Thumbnail` and zero
/// volume/local ids, since Telegram dropped the legacy photo location): the
/// file type + reference flag, the photo's DC, its reference, its id and
/// access hash, then the photo-size source triple, the `[30, 4]` version —
/// RLE over zeros, URL-safe base64, no padding.
pub fn pack_photo_file_id(
    id: i64,
    access_hash: i64,
    dc_id: i32,
    file_reference: &[u8],
    size_type: &str,
) -> String {
    pack_thumbnail_file_id(
        FILE_TYPE_PHOTO,
        FILE_TYPE_PHOTO,
        id,
        access_hash,
        dc_id,
        file_reference,
        size_type,
    )
}

/// The photo-family packing shared by message photos (`file_type` PHOTO) and
/// the thumbnails of both photos and documents (Pyrogram's `Thumbnail._parse`
/// packs those with `file_type`/`thumbnail_file_type` THUMBNAIL): the file
/// type + reference flag, the DC, the reference, the id and access hash,
/// then the zero `volume_id`, the `Thumbnail` source triple and the
/// `[30, 4]` version — RLE over zeros, URL-safe base64, no padding.
pub fn pack_thumbnail_file_id(
    file_type: i32,
    thumbnail_file_type: i32,
    id: i64,
    access_hash: i64,
    dc_id: i32,
    file_reference: &[u8],
    size_type: &str,
) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(64);
    let mut type_value = file_type;
    if !file_reference.is_empty() {
        type_value |= FILE_REFERENCE_FLAG;
    }
    buf.extend_from_slice(&type_value.to_le_bytes());
    buf.extend_from_slice(&dc_id.to_le_bytes());
    if !file_reference.is_empty() {
        tl_write_bytes(file_reference, &mut buf);
    }
    buf.extend_from_slice(&id.to_le_bytes());
    buf.extend_from_slice(&access_hash.to_le_bytes());
    // The photo-family extra fields.
    buf.extend_from_slice(&0i64.to_le_bytes()); // volume_id
    buf.extend_from_slice(&THUMBNAIL_SOURCE_THUMBNAIL.to_le_bytes());
    buf.extend_from_slice(&thumbnail_file_type.to_le_bytes());
    buf.extend_from_slice(
        &i32::from(size_type.as_bytes().first().copied().unwrap_or(b'x')).to_le_bytes(),
    );
    buf.extend_from_slice(&0i32.to_le_bytes()); // local_id
    buf.push(FILE_ID_MINOR);
    buf.push(FILE_ID_MAJOR);
    b64_urlsafe_encode(&rle_encode(&buf))
}

// ---------------------------------------------------------------------------
// file_unique_id

/// A photo `file_unique_id` the way Pyrogram packs it
/// (`FileUniqueId(file_unique_type = Document, media_id)`) — the document
/// unique type byte pair plus the photo id, RLE + URL-safe base64.
pub fn pack_document_unique_id(id: i64) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(12);
    buf.extend_from_slice(&FILE_UNIQUE_TYPE_DOCUMENT.to_le_bytes());
    buf.extend_from_slice(&id.to_le_bytes());
    b64_urlsafe_encode(&rle_encode(&buf))
}

// ---------------------------------------------------------------------------
// file_id (documents)

/// A document-family `file_id` exactly the way Pyrogram 2.0.106 packs one
/// (`Video`/`Audio`/`Voice`/`Animation`/`VideoNote`/`Sticker`/`Document`
/// `._parse` → `FileId` with a document `file_type`): the file type +
/// reference flag, the DC, the reference, the id and access hash, then the
/// `[30, 4]` version trailer — RLE over zeros, URL-safe base64, no padding.
///
/// Bug-compat: Pyrogram's `FileId.encode` writes the version trailer through
/// its `elif file_type in DOCUMENT_TYPES` branch, which is only taken when
/// the *flagged* type value is still a plain type — i.e. when there is no
/// file reference. An empty reference therefore ends up with the version
/// written twice: first as two 4-byte ints, then as the usual `[minor, major]`
/// byte pair; real documents always carry a reference, which is what keeps
/// these ids interchangeable with Bot API ones. The quirk is replicated so
/// the output is byte-identical in every case (the decoder ignores trailing
/// bytes either way).
pub fn pack_document_file_id(
    file_type: i32,
    id: i64,
    access_hash: i64,
    dc_id: i32,
    file_reference: &[u8],
) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(64);
    let mut type_value = file_type;
    if !file_reference.is_empty() {
        type_value |= FILE_REFERENCE_FLAG;
    }
    buf.extend_from_slice(&type_value.to_le_bytes());
    buf.extend_from_slice(&dc_id.to_le_bytes());
    if !file_reference.is_empty() {
        tl_write_bytes(file_reference, &mut buf);
    }
    buf.extend_from_slice(&id.to_le_bytes());
    buf.extend_from_slice(&access_hash.to_le_bytes());
    // The document-family trailing version bytes (see the doc comment for
    // the empty-reference quirk: Pyrogram writes `struct.pack("<ii", minor,
    // major)` — two ints — inside its document branch, then the usual
    // `[minor, major]` byte pair).
    if file_reference.is_empty() {
        buf.extend_from_slice(&(FILE_ID_MINOR as i32).to_le_bytes());
        buf.extend_from_slice(&(FILE_ID_MAJOR as i32).to_le_bytes());
    }
    buf.push(FILE_ID_MINOR);
    buf.push(FILE_ID_MAJOR);
    b64_urlsafe_encode(&rle_encode(&buf))
}

// ---------------------------------------------------------------------------
// decode (send-by-file_id)

/// The `Err` payload shape Pyrogram produces for a file id that does not
/// decode at all (`get_input_media_from_file_id`'s ValueError).
fn undecodable_file_id(file_id: &str) -> Value {
    err_payload(
        "invalid_file_id",
        format!(
            "Failed to decode \"{file_id}\". The value does not represent an existing local file, \
             HTTP URL, or valid file id."
        ),
    )
}

/// The `(id, access_hash, file_reference)` of a **document-family** file_id,
/// checked against the one type the calling send method accepts — the
/// stateless `send_video(file_id=…)`-style re-sends, with Pyrogram's exact
/// type-mismatch error text (`Expected VIDEO, got DOCUMENT file id instead`).
pub fn unpack_document_file_id(
    file_id: &str,
    expected_file_type: i32,
) -> Result<(i64, i64, Vec<u8>), Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    if decoded.file_type == expected_file_type {
        return Ok((decoded.id, decoded.access_hash, decoded.file_reference));
    }

    let expected = file_type_name(expected_file_type).unwrap_or("UNKNOWN");
    let got = file_type_name(decoded.file_type).unwrap_or("UNKNOWN");
    Err(err_payload(
        "invalid_file_id",
        format!("Expected {expected}, got {got} file id instead"),
    ))
}

/// The decoded identity fields every file_id layout shares.
struct RawFileId {
    file_type: i32,
    #[allow(dead_code)] // the DC is not needed to re-send, only to download
    dc_id: i32,
    file_reference: Vec<u8>,
    id: i64,
    access_hash: i64,
}

/// Decode the common prefix of any file_id: type + flags, DC, optional
/// reference, then the `(id, access_hash)` pair. Document ids end there
/// (trailing bytes — version trailers, possibly doubled — are ignored,
/// exactly like Pyrogram's decoder); photo ids continue with their location
/// fields, read separately by [`unpack_photo_location`].
fn unpack_raw_file_id(file_id: &str) -> Result<RawFileId, Value> {
    let invalid = || undecodable_file_id(file_id);

    let data = b64_urlsafe_decode(file_id).ok_or_else(invalid)?;
    let data = rle_decode(&data);
    if data.len() < 2 {
        return Err(invalid());
    }

    // Trailing `[minor, major]` version bytes (major < 4 has no minor); the
    // document family may carry a doubled trailer — decoding ignores it.
    let major = data[data.len() - 1];
    let body = if major >= 4 {
        &data[..data.len() - 2]
    } else {
        &data[..data.len() - 1]
    };
    if body.len() < 16 {
        return Err(invalid());
    }

    let raw_type = i32::from_le_bytes(body[0..4].try_into().expect("checked length"));
    if raw_type & WEB_LOCATION_FLAG != 0 {
        return Err(invalid());
    }
    let has_file_reference = raw_type & FILE_REFERENCE_FLAG != 0;
    let file_type = raw_type & !(WEB_LOCATION_FLAG | FILE_REFERENCE_FLAG);
    if file_type_name(file_type).is_none() {
        return Err(invalid());
    }
    let dc_id = i32::from_le_bytes(body[4..8].try_into().expect("checked length"));

    let mut offset = 8usize;
    let file_reference = if has_file_reference {
        tl_read_bytes(body, &mut offset).ok_or_else(invalid)?
    } else {
        Vec::new()
    };

    if body.len() < offset + 16 {
        return Err(invalid());
    }
    let id = i64::from_le_bytes(body[offset..offset + 8].try_into().expect("checked length"));
    let access_hash = i64::from_le_bytes(
        body[offset + 8..offset + 16]
            .try_into()
            .expect("checked length"),
    );

    Ok(RawFileId {
        file_type,
        dc_id,
        file_reference,
        id,
        access_hash,
    })
}

/// The `thumb_size` a photo-family file_id carries (the size letter riding
/// inside its thumbnail-source triple). Only `ThumbnailSource::THUMBNAIL`
/// ids — the only kind this core packs, and the only kind Bot API photo
/// ids use — are accepted.
fn unpack_photo_location(file_id: &str, body: &[u8]) -> Result<String, Value> {
    let invalid = || undecodable_file_id(file_id);

    // Where the photo location fields start: past the optional reference
    // (already consumed by `unpack_raw_file_id`) and the id/access-hash pair.
    let mut cursor = 8usize;
    let raw_type = i32::from_le_bytes(body[0..4].try_into().expect("checked length"));
    if raw_type & FILE_REFERENCE_FLAG != 0 && tl_read_bytes(body, &mut cursor).is_none() {
        return Err(invalid());
    }
    let ids_end = cursor + 16;

    // volume_id (8) + thumbnail_source (4) + the THUMBNAIL source triple
    // (file type, size letter, local id — 12 bytes).
    if body.len() < ids_end + 8 + 4 + 12 {
        return Err(invalid());
    }
    let source = i32::from_le_bytes(
        body[ids_end + 8..ids_end + 12]
            .try_into()
            .expect("checked length"),
    );
    // Pyrogram's `ThumbnailSource::THUMBNAIL` (1).
    if source != THUMBNAIL_SOURCE_THUMBNAIL {
        return Err(invalid());
    }
    let size = i32::from_le_bytes(
        body[ids_end + 16..ids_end + 20]
            .try_into()
            .expect("checked length"),
    );
    Ok((size as u8 as char).to_string())
}

/// The `(id, access_hash, file_reference)` a photo `file_id` carries — the
/// stateless way `send_photo(file_id=…)` re-sends an existing photo, exactly
/// like Pyrogram's `get_input_media_from_file_id(photo, FileType.PHOTO)`.
pub fn unpack_photo_file_id(file_id: &str) -> Result<(i64, i64, Vec<u8>), Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    if decoded.file_type == FILE_TYPE_PHOTO {
        return Ok((decoded.id, decoded.access_hash, decoded.file_reference));
    }

    let got = file_type_name(decoded.file_type).unwrap_or("UNKNOWN");
    Err(err_payload(
        "invalid_file_id",
        format!("Expected PHOTO, got {got} file id instead"),
    ))
}

/// The `file_id` payload of `send_cached_media` — Pyrogram's
/// `get_input_media_from_file_id(file_id)` with no expected type: the
/// decoded identity fields plus which of the two re-send families (photo or
/// document) the id belongs to.
#[derive(Debug)]
pub struct SendableFileId {
    pub file_type: i32,
    pub is_photo: bool,
    pub id: i64,
    pub access_hash: i64,
    pub file_reference: Vec<u8>,
}

/// Decode any re-sendable `file_id` for the generic cached-media send:
/// photo-family ids answer an `InputPhoto`, document-family ids an
/// `InputDocument` (Pyrogram's `PHOTO_TYPES` / `DOCUMENT_TYPES` split —
/// every type is one or the other). The download-only kinds — thumbnails
/// and chat photos — and undecodable values are refused with Pyrogram's
/// exact error payloads.
pub fn unpack_sendable_file_id(file_id: &str) -> Result<SendableFileId, Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    // Pyrogram's `FileType.THUMBNAIL` / `FileType.CHAT_PHOTO`: "This file id
    // can only be used for download".
    if matches!(decoded.file_type, FILE_TYPE_THUMBNAIL | 1) {
        return Err(err_payload(
            "invalid_file_id",
            format!("This file id can only be used for download: {file_id}"),
        ));
    }

    let is_photo = is_photo_file_type(decoded.file_type);
    Ok(SendableFileId {
        file_type: decoded.file_type,
        is_photo,
        id: decoded.id,
        access_hash: decoded.access_hash,
        file_reference: decoded.file_reference,
    })
}

/// A parsed file_id's full download identity — everything
/// `upload.getFile` needs to locate the bytes: the type (to pick the input
/// location kind), the `(id, access_hash, file_reference)` triple, and the
/// `thumb_size` (the size letter a photo id carries; documents use the
/// empty string, which MTProto reads as "the file itself").
pub struct DownloadFileId {
    pub file_type: i32,
    pub id: i64,
    pub access_hash: i64,
    pub file_reference: Vec<u8>,
    pub thumb_size: String,
}

/// Decode any photo- or document-family file_id into its download identity
/// (Pyrogram's `Client.download_media` takes the same detour through
/// `FileId.decode`). Ids that are only usable as download handles but never
/// re-sendable (thumbnails, chat photos) decode fine here — downloads are
/// exactly what they are for.
pub fn unpack_download_file_id(file_id: &str) -> Result<DownloadFileId, Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    let thumb_size = if is_photo_file_type(decoded.file_type) {
        // Re-derive the body: the photo location fields follow the shared
        // prefix, so re-decode with the raw bytes the same way.
        let data = b64_urlsafe_decode(file_id).ok_or_else(|| undecodable_file_id(file_id))?;
        let data = rle_decode(&data);
        let major = data[data.len() - 1];
        let body = if major >= 4 {
            &data[..data.len() - 2]
        } else {
            &data[..data.len() - 1]
        };
        unpack_photo_location(file_id, body)?
    } else {
        String::new()
    };

    Ok(DownloadFileId {
        file_type: decoded.file_type,
        id: decoded.id,
        access_hash: decoded.access_hash,
        file_reference: decoded.file_reference,
        thumb_size,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Golden vectors computed from the TDLib/Pyrogram spec by an independent
    /// implementation (see the repo history): they pin the byte layout, the
    /// zero-RLE, the padding and the base64 alphabet.
    #[test]
    fn pack_photo_file_id_matches_the_golden_vectors() {
        // file_reference = bytes(range(32)) — zero runs exercise the RLE.
        assert_eq!(
            pack_photo_file_id(
                0x0102_0304_0506_0708,
                0x1122_3344_5566_7788,
                4,
                &[
                    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
                    21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31
                ],
                "x"
            ),
            "AgACAgQAAyAAAQECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8AAwgHBgUEAwIBiHdmVUQzIhEACAEAAwIAA3gABx4E"
        );
        // An ordinary reference without zeros, negative access hash.
        assert_eq!(
            pack_photo_file_id(
                5253894098511084693,
                -7539493366264245473,
                2,
                b"regular_ref_no_zeros",
                "x"
            ),
            "AgACAgIAAxRyZWd1bGFyX3JlZl9ub196ZXJvcwADlTxGpdiU6Ugf02e1ulZelwAIAQADAgADeAAHHgQ"
        );
        // A reference that is all zeros.
        assert_eq!(
            pack_photo_file_id(1, 2, 1, b"\x00\x00\x00", "m"),
            "AgACAgEAAwMAAwEABwIADwEAAwIAA20ABx4E"
        );
        // An empty reference: no file-reference flag, no TL bytes.
        assert_eq!(
            pack_photo_file_id(-1, -2, 3, b"", "w"),
            "AgADAwAD___________-_________wAIAQADAgADdwAHHgQ"
        );
    }

    /// The unique id is pinned too (Pyrogram's `FileUniqueId` with the
    /// document unique type).
    #[test]
    fn pack_document_unique_id_matches_the_golden_vectors() {
        assert_eq!(
            pack_document_unique_id(0x0102_0304_0506_0708),
            "AgADCAcGBQQDAgE"
        );
        assert_eq!(
            pack_document_unique_id(5253894098511084693),
            "AgADlTxGpdiU6Ug"
        );
        assert_eq!(pack_document_unique_id(1), "AgADAQAH");
        assert_eq!(pack_document_unique_id(-1), "AgAD__________8");
    }

    /// Decoding is the packer's inverse: every packed id re-yields its photo
    /// identity (this is the stateless `send_photo(file_id=…)` path).
    #[test]
    fn unpack_round_trips_the_packer() {
        let (id, access_hash, file_reference) = (
            12345678901234i64,
            -98765432109876i64,
            b"ref\x00with\x00zeros\x00".to_vec(),
        );
        let packed = pack_photo_file_id(id, access_hash, 4, &file_reference, "x");
        assert_eq!(
            unpack_photo_file_id(&packed),
            Ok((id, access_hash, file_reference))
        );

        let empty_ref = pack_photo_file_id(-1, -2, 3, b"", "w");
        assert_eq!(unpack_photo_file_id(&empty_ref), Ok((-1, -2, Vec::new())));
    }

    /// Only photo file ids decode through the photo path; documents, web ids
    /// and garbage are rejected with Pyrogram's error payload.
    #[test]
    fn unpack_rejects_non_photos() {
        // A *document* file id (type 5): decodes fine as bytes, rejected as a
        // photo — built by hand with the same layout, document family.
        let mut buf: Vec<u8> = Vec::new();
        buf.extend_from_slice(&(5i32 | FILE_REFERENCE_FLAG).to_le_bytes());
        buf.extend_from_slice(&1i32.to_le_bytes());
        tl_write_bytes(b"ref", &mut buf);
        buf.extend_from_slice(&7i64.to_le_bytes());
        buf.extend_from_slice(&8i64.to_le_bytes());
        buf.extend_from_slice(&30u8.to_le_bytes());
        buf.push(4);
        let document = b64_urlsafe_encode(&rle_encode(&buf));
        assert!(unpack_photo_file_id(&document).is_err());

        // Truncated, web-location, and non-base64 input.
        assert!(unpack_photo_file_id("A").is_err());
        assert!(unpack_photo_file_id("").is_err());
        assert!(unpack_photo_file_id("!!!!").is_err());
    }

    // -- document family -----------------------------------------------------

    /// The document packer pins the layout Pyrogram 2.0.106 produces —
    /// including its doubled version trailer when the file reference is
    /// empty (see `pack_document_file_id`'s doc comment).
    #[test]
    fn pack_document_file_id_matches_the_golden_vectors() {
        // A VIDEO (type 4) with a reference: type+flag, dc, reference,
        // id, access hash, single [30, 4] trailer. (Golden vectors below
        // are computed by running real Pyrogram 2.0.106's `FileId.encode`.)
        assert_eq!(
            pack_document_file_id(FILE_TYPE_VIDEO, 7, 8, 1, b"ref"),
            "BAACAgEAAwNyZWYHAAcIAAceBA"
        );
        // An AUDIO (type 9) with a zero-riddled reference.
        assert_eq!(
            pack_document_file_id(
                FILE_TYPE_AUDIO,
                0x0102_0304_0506_0708,
                -1,
                2,
                b"\x00\x00\x01"
            ),
            "CQACAgIAAwMAAgEIBwYFBAMCAf__________HgQ"
        );
        // A DOCUMENT (type 5) with an empty reference: the trailer doubles
        // (Pyrogram's `elif file_type in DOCUMENT_TYPES` quirk).
        assert_eq!(
            pack_document_file_id(FILE_TYPE_DOCUMENT, 1, 2, 3, b""),
            "BQADAwADAQAHAgAHHgADBAADHgQ"
        );
        // An ANIMATION (type 10) and a STICKER (type 8), same quirk.
        assert_eq!(
            pack_document_file_id(FILE_TYPE_ANIMATION, 5, 6, 1, b""),
            "CgADAQADBQAHBgAHHgADBAADHgQ"
        );
        assert_eq!(
            pack_document_file_id(FILE_TYPE_STICKER, -1, -2, 3, b""),
            "CAADAwAD___________-_________x4AAwQAAx4E"
        );
        // A VOICE (type 3) with a zero byte inside the reference.
        assert_eq!(
            pack_document_file_id(FILE_TYPE_VOICE, 42, -43, 4, b"ref\x00"),
            "AwACAgQAAwRyZWYABCoAB9X_________HgQ"
        );
        // A VIDEO_NOTE (type 13) with an ordinary reference.
        assert_eq!(
            pack_document_file_id(
                FILE_TYPE_VIDEO_NOTE,
                5253894098511084693,
                -7539493366264245473,
                2,
                b"regular_ref_no_zeros"
            ),
            "DQACAgIAAxRyZWd1bGFyX3JlZl9ub196ZXJvcwADlTxGpdiU6Ugf02e1ulZelx4E"
        );
    }

    /// Document ids round-trip through the packer, and the strict per-method
    /// type check reproduces Pyrogram's exact mismatch error.
    #[test]
    fn unpack_document_round_trips_and_type_checks() {
        let packed = pack_document_file_id(FILE_TYPE_VIDEO, 42, -43, 4, b"ref\x00");
        assert_eq!(
            unpack_document_file_id(&packed, FILE_TYPE_VIDEO),
            Ok((42, -43, b"ref\x00".to_vec()))
        );

        // A video id offered to send_document: Pyrogram's exact error.
        let err = unpack_document_file_id(&packed, FILE_TYPE_DOCUMENT).unwrap_err();
        assert_eq!(
            err.get("message").and_then(|m| m.as_str()),
            Some("Expected DOCUMENT, got VIDEO file id instead")
        );

        // The empty-reference id decodes as well (the doubled trailer is
        // trailing noise to the decoder, like Pyrogram's).
        let empty = pack_document_file_id(FILE_TYPE_ANIMATION, 5, 6, 1, b"");
        assert_eq!(
            unpack_document_file_id(&empty, FILE_TYPE_ANIMATION),
            Ok((5, 6, Vec::new()))
        );

        // Garbage and photos are rejected.
        assert!(unpack_document_file_id("!!!!", FILE_TYPE_DOCUMENT).is_err());
        let photo = pack_photo_file_id(1, 2, 1, b"r", "x");
        assert!(unpack_document_file_id(&photo, FILE_TYPE_DOCUMENT).is_err());
    }

    /// The download decoder pulls the location fields out of both families.
    #[test]
    fn unpack_download_file_id_extracts_the_locations() {
        // A photo id: thumb size from the thumbnail-source triple.
        let photo = pack_photo_file_id(11, -12, 2, b"ref", "w");
        let decoded = unpack_download_file_id(&photo).expect("decodable");
        assert_eq!(decoded.file_type, FILE_TYPE_PHOTO);
        assert_eq!((decoded.id, decoded.access_hash), (11, -12));
        assert_eq!(decoded.thumb_size, "w");

        // A document id: empty thumb size ("the file itself").
        let video = pack_document_file_id(FILE_TYPE_VIDEO, 21, 22, 4, b"ref");
        let decoded = unpack_download_file_id(&video).expect("decodable");
        assert_eq!(decoded.file_type, FILE_TYPE_VIDEO);
        assert_eq!(decoded.thumb_size, "");

        // Garbage still rejected.
        assert!(unpack_download_file_id("!!!!").is_err());
    }

    /// The generic cached-media decoder splits the families the way
    /// Pyrogram's `get_input_media_from_file_id` does: photo ids answer the
    /// photo family, document ids the document family — whatever their
    /// concrete type — and the download-only kinds are refused with
    /// Pyrogram's exact message.
    #[test]
    fn unpack_sendable_file_id_splits_the_families() {
        let photo = pack_photo_file_id(11, -12, 2, b"ref", "w");
        let decoded = unpack_sendable_file_id(&photo).expect("decodable");
        assert!(decoded.is_photo);
        assert_eq!(decoded.file_type, FILE_TYPE_PHOTO);
        assert_eq!((decoded.id, decoded.access_hash), (11, -12));

        let sticker = pack_document_file_id(FILE_TYPE_STICKER, 42, -43, 4, b"ref");
        let decoded = unpack_sendable_file_id(&sticker).expect("decodable");
        assert!(!decoded.is_photo);
        assert_eq!(decoded.file_type, FILE_TYPE_STICKER);
        assert_eq!((decoded.id, decoded.access_hash), (42, -43));

        // A thumbnail id: Pyrogram's download-only refusal.
        let thumb = pack_thumbnail_file_id(
            FILE_TYPE_THUMBNAIL,
            FILE_TYPE_THUMBNAIL,
            7,
            8,
            2,
            b"ref",
            "m",
        );
        let err = unpack_sendable_file_id(&thumb).unwrap_err();
        assert_eq!(
            err.get("message").and_then(|m| m.as_str()),
            Some(format!("This file id can only be used for download: {thumb}").as_str())
        );

        // A chat photo id (type 1, the other download-only kind), built by
        // hand the same way the unpack tests build foreign types.
        let mut buf: Vec<u8> = Vec::new();
        buf.extend_from_slice(&(1i32 | FILE_REFERENCE_FLAG).to_le_bytes());
        buf.extend_from_slice(&1i32.to_le_bytes());
        tl_write_bytes(b"ref", &mut buf);
        buf.extend_from_slice(&7i64.to_le_bytes());
        buf.extend_from_slice(&8i64.to_le_bytes());
        buf.push(FILE_ID_MINOR);
        buf.push(FILE_ID_MAJOR);
        let chat_photo = b64_urlsafe_encode(&rle_encode(&buf));
        let err = unpack_sendable_file_id(&chat_photo).unwrap_err();
        assert_eq!(
            err.get("message").and_then(|m| m.as_str()),
            Some(format!("This file id can only be used for download: {chat_photo}").as_str())
        );

        // Garbage is the undecodable-file-id payload.
        assert!(unpack_sendable_file_id("!!!!").is_err());
    }
}
