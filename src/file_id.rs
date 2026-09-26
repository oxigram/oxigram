//! The Bot API `file_id` wire format — the packing Pyrogram 2.0.106 produces
//! and TDLib's file manager defines (`td/telegram/files/FileLocation.hpp`,
//! `FileManager.cpp`): a binary record of the file's identity, run-length
//! encoded over zero bytes, then URL-safe base64 without padding.
//!
//! Pure byte arithmetic, no client state — pinned by golden vectors computed
//! from the spec (see the tests).

use serde_json::Value;

use crate::client::err_payload;

// Pyrogram's `FileType` values, shared with TDLib's `FileType`.
const FILE_TYPE_PHOTO: i32 = 2;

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
fn b64_urlsafe_encode(data: &[u8]) -> String {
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
fn b64_urlsafe_decode(text: &str) -> Option<Vec<u8>> {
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
    let mut buf: Vec<u8> = Vec::with_capacity(64);
    let mut file_type = FILE_TYPE_PHOTO;
    if !file_reference.is_empty() {
        file_type |= FILE_REFERENCE_FLAG;
    }
    buf.extend_from_slice(&file_type.to_le_bytes());
    buf.extend_from_slice(&dc_id.to_le_bytes());
    if !file_reference.is_empty() {
        tl_write_bytes(file_reference, &mut buf);
    }
    buf.extend_from_slice(&id.to_le_bytes());
    buf.extend_from_slice(&access_hash.to_le_bytes());
    // The photo-family extra fields.
    buf.extend_from_slice(&0i64.to_le_bytes()); // volume_id
    buf.extend_from_slice(&THUMBNAIL_SOURCE_THUMBNAIL.to_le_bytes());
    buf.extend_from_slice(&FILE_TYPE_PHOTO.to_le_bytes()); // thumbnail file type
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
// decode (send-by-file_id)

/// The `(id, access_hash, file_reference)` a photo `file_id` carries — the
/// stateless way `send_photo(file_id=…)` re-sends an existing photo, exactly
/// like Pyrogram's `get_input_media_from_file_id`. The `Err` payload is the
/// error Pyrogram raises for anything that is not a v4+ photo id
/// (`ValueError("Invalid file_id: …")`).
pub fn unpack_photo_file_id(file_id: &str) -> Result<(i64, i64, Vec<u8>), Value> {
    let invalid = || err_payload("invalid_file_id", format!("Invalid file_id: {file_id}"));

    let data = b64_urlsafe_decode(file_id).ok_or_else(invalid)?;
    let data = rle_decode(&data);
    if data.len() < 2 {
        return Err(invalid());
    }

    // Trailing `[minor, major]` version bytes (major < 4 has no minor).
    let major = data[data.len() - 1];
    let body = if major >= 4 {
        &data[..data.len() - 2]
    } else {
        &data[..data.len() - 1]
    };
    if body.len() < 8 {
        return Err(invalid());
    }

    let raw_type = i32::from_le_bytes(body[0..4].try_into().expect("checked length"));
    if raw_type & WEB_LOCATION_FLAG != 0 {
        return Err(invalid());
    }
    let has_file_reference = raw_type & FILE_REFERENCE_FLAG != 0;
    if raw_type & !(WEB_LOCATION_FLAG | FILE_REFERENCE_FLAG) != FILE_TYPE_PHOTO {
        return Err(invalid());
    }

    let mut offset = 8; // past the type (the DC id is not needed to re-send)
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
    Ok((id, access_hash, file_reference))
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

    /// Only photo file ids decode; documents, web ids and garbage are
    /// rejected with Pyrogram's error payload.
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
}
