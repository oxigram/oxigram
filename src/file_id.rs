//! The Bot API `file_id` format as Pyrogram 2.0.106 packs it (defined by
//! TDLib's `td/telegram/files/FileLocation.hpp`): a binary record of the
//! file's identity, zero-run-length encoded, then URL-safe base64 without
//! padding. Pinned by golden vectors in the tests.

use serde_json::Value;

use crate::client::bridge::err_payload;

// Pyrogram's (and TDLib's) `FileType` values. See `is_photo_file_type` for
// which use the photo layout; the rest share the document layout.
pub(crate) const FILE_TYPE_PHOTO: i32 = 2;
pub(crate) const FILE_TYPE_THUMBNAIL: i32 = 0;
pub(crate) const FILE_TYPE_VOICE: i32 = 3;
pub(crate) const FILE_TYPE_VIDEO: i32 = 4;
pub(crate) const FILE_TYPE_DOCUMENT: i32 = 5;
pub(crate) const FILE_TYPE_STICKER: i32 = 8;
pub(crate) const FILE_TYPE_AUDIO: i32 = 9;
pub(crate) const FILE_TYPE_ANIMATION: i32 = 10;
pub(crate) const FILE_TYPE_VIDEO_NOTE: i32 = 13;
/// A Telegram Passport file (TDLib's `Secure`), which lives in a secure file
/// location and can only be downloaded.
pub(crate) const FILE_TYPE_SECURE: i32 = 15;
const FILE_TYPE_SECURE_RAW: i32 = 14;
const FILE_TYPE_CHAT_PHOTO: i32 = 1;
const FILE_TYPE_ENCRYPTED_THUMBNAIL: i32 = 11;
const FILE_TYPE_WALLPAPER: i32 = 12;

// Pyrogram's `FileType` names, for its type-mismatch error text.
fn file_type_name(file_type: i32) -> Option<&'static str> {
    Some(match file_type {
        FILE_TYPE_THUMBNAIL => "THUMBNAIL",
        FILE_TYPE_CHAT_PHOTO => "CHAT_PHOTO",
        FILE_TYPE_PHOTO => "PHOTO",
        FILE_TYPE_VOICE => "VOICE",
        FILE_TYPE_VIDEO => "VIDEO",
        FILE_TYPE_DOCUMENT => "DOCUMENT",
        6 => "ENCRYPTED",
        7 => "TEMP",
        FILE_TYPE_STICKER => "STICKER",
        FILE_TYPE_AUDIO => "AUDIO",
        FILE_TYPE_ANIMATION => "ANIMATION",
        FILE_TYPE_ENCRYPTED_THUMBNAIL => "ENCRYPTED_THUMBNAIL",
        FILE_TYPE_WALLPAPER => "WALLPAPER",
        FILE_TYPE_VIDEO_NOTE => "VIDEO_NOTE",
        FILE_TYPE_SECURE_RAW => "SECURE_RAW",
        FILE_TYPE_SECURE => "SECURE",
        16 => "BACKGROUND",
        17 => "DOCUMENT_AS_FILE",
        _ => return None,
    })
}

/// True for the file types Pyrogram groups as `PHOTO_TYPES` — the ids that
/// carry the photo-specific location fields (volume, thumbnail source, …).
pub(crate) fn is_photo_file_type(file_type: i32) -> bool {
    matches!(
        file_type,
        FILE_TYPE_THUMBNAIL
            | FILE_TYPE_CHAT_PHOTO
            | FILE_TYPE_PHOTO
            | FILE_TYPE_ENCRYPTED_THUMBNAIL
            | FILE_TYPE_WALLPAPER
    )
}

// The 4 bytes allocated for the file type also carry two flags (TDLib's
// `WEB_LOCATION_FLAG` / `FILE_REFERENCE_FLAG`).
const WEB_LOCATION_FLAG: i32 = 1 << 24;
const FILE_REFERENCE_FLAG: i32 = 1 << 25;

// Pyrogram's `ThumbnailSource` values.
const THUMBNAIL_SOURCE_THUMBNAIL: i32 = 1;
const THUMBNAIL_SOURCE_CHAT_PHOTO_SMALL: i32 = 2;
const THUMBNAIL_SOURCE_CHAT_PHOTO_BIG: i32 = 3;
const THUMBNAIL_SOURCE_STICKER_SET_THUMBNAIL: i32 = 4;

// The `[minor, major]` version trailer; 30 is Pyrogram 2.0.106's minor.
const FILE_ID_MINOR: u8 = 30;
const FILE_ID_MAJOR: u8 = 4;

// Pyrogram's `FileUniqueType` values.
const FILE_UNIQUE_TYPE_DOCUMENT: i32 = 2;
const FILE_UNIQUE_TYPE_SECURE: i32 = 3;

// ---------------------------------------------------------------------------
// Primitives

/// TDLib's `zero_encode`: runs of zero bytes collapse into `00 <count>`, a
/// count byte holding at most 255 (longer runs take several pairs).
fn rle_encode(input: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(input.len());
    let mut zeros = 0usize;
    for &b in input {
        if b == 0 {
            zeros += 1;
            if zeros == usize::from(u8::MAX) {
                out.extend([0, u8::MAX]);
                zeros = 0;
            }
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

/// A message photo's `file_id`, as Pyrogram's `Photo._parse` packs it.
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

/// The photo-layout packing, shared by message photos (type PHOTO) and
/// photo/document thumbnails (type THUMBNAIL, as `Thumbnail._parse` packs
/// them): type + reference flag, DC, reference, id, access hash, a zero
/// `volume_id`, the `Thumbnail` source triple, and the version trailer.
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

/// A user's or chat's profile photo `file_id`, small or big, as Pyrogram's
/// `ChatPhoto._parse` packs it: type CHAT_PHOTO, DC, the photo id, a zero
/// access hash and `volume_id`, then the chat-photo source (size, the
/// photo's marked chat id and that chat's access hash, a zero `local_id`).
pub fn pack_chat_photo_file_id(
    photo_id: i64,
    dc_id: i32,
    chat_id: i64,
    chat_access_hash: i64,
    big: bool,
) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(48);
    buf.extend_from_slice(&FILE_TYPE_CHAT_PHOTO.to_le_bytes());
    buf.extend_from_slice(&dc_id.to_le_bytes());
    buf.extend_from_slice(&photo_id.to_le_bytes());
    buf.extend_from_slice(&0i64.to_le_bytes()); // access_hash
    buf.extend_from_slice(&0i64.to_le_bytes()); // volume_id
    let source = if big {
        THUMBNAIL_SOURCE_CHAT_PHOTO_BIG
    } else {
        THUMBNAIL_SOURCE_CHAT_PHOTO_SMALL
    };
    buf.extend_from_slice(&source.to_le_bytes());
    buf.extend_from_slice(&chat_id.to_le_bytes());
    buf.extend_from_slice(&chat_access_hash.to_le_bytes());
    buf.extend_from_slice(&0i32.to_le_bytes()); // local_id
    buf.push(FILE_ID_MINOR);
    buf.push(FILE_ID_MAJOR);
    b64_urlsafe_encode(&rle_encode(&buf))
}

/// A sticker set's own thumbnail `file_id`, in the layout Pyrogram's
/// `FileId` decodes for its `STICKER_SET_THUMBNAIL` source: type
/// THUMBNAIL, DC, the set's id and access hash (as the media id and access
/// hash too), a zero `volume_id`, then the source with the set's id, its
/// access hash and the thumbnail's version as `local_id`.
pub fn pack_sticker_set_thumbnail_file_id(
    set_id: i64,
    access_hash: i64,
    dc_id: i32,
    thumb_version: i32,
) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(56);
    buf.extend_from_slice(&FILE_TYPE_THUMBNAIL.to_le_bytes());
    buf.extend_from_slice(&dc_id.to_le_bytes());
    buf.extend_from_slice(&set_id.to_le_bytes());
    buf.extend_from_slice(&access_hash.to_le_bytes());
    buf.extend_from_slice(&0i64.to_le_bytes()); // volume_id
    buf.extend_from_slice(&THUMBNAIL_SOURCE_STICKER_SET_THUMBNAIL.to_le_bytes());
    buf.extend_from_slice(&set_id.to_le_bytes());
    buf.extend_from_slice(&access_hash.to_le_bytes());
    buf.extend_from_slice(&thumb_version.to_le_bytes()); // local_id
    buf.push(FILE_ID_MINOR);
    buf.push(FILE_ID_MAJOR);
    b64_urlsafe_encode(&rle_encode(&buf))
}

// ---------------------------------------------------------------------------
// file_unique_id

/// A `file_unique_id` with the document unique type, as Pyrogram packs it
/// for photos too.
pub fn pack_document_unique_id(id: i64) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(12);
    buf.extend_from_slice(&FILE_UNIQUE_TYPE_DOCUMENT.to_le_bytes());
    buf.extend_from_slice(&id.to_le_bytes());
    b64_urlsafe_encode(&rle_encode(&buf))
}

/// The `file_unique_id` of a Telegram Passport file: the secure unique type
/// over the file's id.
pub fn pack_secure_unique_id(id: i64) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(12);
    buf.extend_from_slice(&FILE_UNIQUE_TYPE_SECURE.to_le_bytes());
    buf.extend_from_slice(&id.to_le_bytes());
    b64_urlsafe_encode(&rle_encode(&buf))
}

/// Whether a file type is a Telegram Passport file's, which downloads from a
/// secure file location.
pub(crate) fn is_secure_file_type(file_type: i32) -> bool {
    matches!(file_type, FILE_TYPE_SECURE | FILE_TYPE_SECURE_RAW)
}

/// The `file_unique_id` of a sticker set's thumbnail: the document unique
/// type over the set's id and the thumbnail's version, so a new thumbnail
/// gets a new unique id.
pub fn pack_sticker_set_thumbnail_unique_id(set_id: i64, thumb_version: i32) -> String {
    let mut buf: Vec<u8> = Vec::with_capacity(16);
    buf.extend_from_slice(&FILE_UNIQUE_TYPE_DOCUMENT.to_le_bytes());
    buf.extend_from_slice(&set_id.to_le_bytes());
    buf.extend_from_slice(&thumb_version.to_le_bytes());
    b64_urlsafe_encode(&rle_encode(&buf))
}

// ---------------------------------------------------------------------------
// file_id (documents)

/// A document-layout `file_id` (video, audio, voice, animation, video note,
/// sticker, document): type + reference flag, DC, reference, id, access
/// hash, and the version trailer.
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
    // The empty-reference quirk (see the doc comment).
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

/// Pyrogram's error for a value that does not decode as a file id.
fn undecodable_file_id(file_id: &str) -> Value {
    err_payload(
        "invalid_file_id",
        format!(
            "Failed to decode \"{file_id}\". The value does not represent an existing local file, \
             HTTP URL, or valid file id."
        ),
    )
}

/// The `(id, access_hash, file_reference)` of a file_id of the expected
/// type; any other type fails with Pyrogram's "Expected X, got Y file id
/// instead".
pub fn unpack_file_id_of_type(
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

/// The decoded identity fields every file_id layout shares, plus the body
/// and where the photo location fields start in it.
struct RawFileId {
    file_type: i32,
    dc_id: i32,
    file_reference: Vec<u8>,
    id: i64,
    access_hash: i64,
    body: Vec<u8>,
    location_offset: usize,
}

/// Decode the prefix every file_id shares: type + flags, DC, optional
/// reference, id and access hash. Trailing bytes after a document id are
/// ignored, as Pyrogram does; photo location fields are read by
/// [`unpack_photo_location`].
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
    // past the type word and the DC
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
        body: body.to_vec(),
        location_offset: offset + 16,
    })
}

/// Where a photo-layout file_id's bytes are: a size of a photo
/// (`THUMBNAIL` source, which Bot API photo ids use), or a chat's profile
/// photo.
enum PhotoLocation {
    Size(String),
    ChatPhoto(ChatPhotoSource),
    StickerSet(StickerSetThumbSource),
}

/// A sticker set's thumbnail, as a sticker-set-thumbnail file_id records
/// it.
#[derive(Debug, PartialEq)]
pub struct StickerSetThumbSource {
    pub set_id: i64,
    pub access_hash: i64,
    pub thumb_version: i32,
}

/// A profile photo's owner, as a chat-photo file_id records it.
#[derive(Debug, PartialEq)]
pub struct ChatPhotoSource {
    /// The owner's marked (Bot API) id.
    pub chat_id: i64,
    pub chat_access_hash: i64,
    pub big: bool,
}

/// Read the location fields of a photo-layout file_id.
fn unpack_photo_location(file_id: &str, decoded: &RawFileId) -> Result<PhotoLocation, Value> {
    let invalid = || undecodable_file_id(file_id);
    let body = &decoded.body;
    let ids_end = decoded.location_offset;
    let i32_at = |at: usize| -> Result<i32, Value> {
        Ok(i32::from_le_bytes(
            body.get(at..at + 4)
                .ok_or_else(invalid)?
                .try_into()
                .expect("4 bytes"),
        ))
    };
    let i64_at = |at: usize| -> Result<i64, Value> {
        Ok(i64::from_le_bytes(
            body.get(at..at + 8)
                .ok_or_else(invalid)?
                .try_into()
                .expect("8 bytes"),
        ))
    };

    // volume_id (8), then the thumbnail source and its own fields.
    let source_at = ids_end + 8;
    match i32_at(source_at)? {
        // file type, size letter, local id
        THUMBNAIL_SOURCE_THUMBNAIL => {
            let size = i32_at(source_at + 8)?;
            Ok(PhotoLocation::Size((size as u8 as char).to_string()))
        }
        // chat id, chat access hash, local id
        source @ (THUMBNAIL_SOURCE_CHAT_PHOTO_SMALL | THUMBNAIL_SOURCE_CHAT_PHOTO_BIG) => {
            Ok(PhotoLocation::ChatPhoto(ChatPhotoSource {
                chat_id: i64_at(source_at + 4)?,
                chat_access_hash: i64_at(source_at + 12)?,
                big: source == THUMBNAIL_SOURCE_CHAT_PHOTO_BIG,
            }))
        }
        // set id, set access hash, local id (the thumbnail's version)
        THUMBNAIL_SOURCE_STICKER_SET_THUMBNAIL => {
            Ok(PhotoLocation::StickerSet(StickerSetThumbSource {
                set_id: i64_at(source_at + 4)?,
                access_hash: i64_at(source_at + 12)?,
                thumb_version: i32_at(source_at + 20)?,
            }))
        }
        _ => Err(invalid()),
    }
}

/// A file_id decoded for `send_cached_media`: its identity and whether it
/// re-sends as a photo or a document.
#[derive(Debug)]
pub struct SendableFileId {
    pub file_type: i32,
    pub is_photo: bool,
    pub id: i64,
    pub access_hash: i64,
    pub file_reference: Vec<u8>,
}

/// Decode a file_id of any re-sendable type. Thumbnails, chat photos and
/// Telegram Passport files are download-only and refused, with Pyrogram's
/// error text.
pub fn unpack_sendable_file_id(file_id: &str) -> Result<SendableFileId, Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    if matches!(
        decoded.file_type,
        FILE_TYPE_THUMBNAIL | FILE_TYPE_CHAT_PHOTO
    ) || is_secure_file_type(decoded.file_type)
    {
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

/// What `upload.getFile` needs to locate a file_id's bytes. `thumb_size` is
/// empty for documents, meaning the file itself; `chat_photo` is set for a
/// profile photo, whose `id` is the photo's.
pub struct DownloadFileId {
    pub file_type: i32,
    /// The datacenter that keeps the file.
    pub dc_id: i32,
    pub id: i64,
    pub access_hash: i64,
    pub file_reference: Vec<u8>,
    pub thumb_size: String,
    pub chat_photo: Option<ChatPhotoSource>,
    pub sticker_set: Option<StickerSetThumbSource>,
}

/// Decode any file_id into its download location, thumbnails and chat
/// photos included.
pub fn unpack_download_file_id(file_id: &str) -> Result<DownloadFileId, Value> {
    let decoded = unpack_raw_file_id(file_id)?;

    let (thumb_size, chat_photo, sticker_set) = if is_photo_file_type(decoded.file_type) {
        match unpack_photo_location(file_id, &decoded)? {
            PhotoLocation::Size(size) => (size, None, None),
            PhotoLocation::ChatPhoto(source) => (String::new(), Some(source), None),
            PhotoLocation::StickerSet(source) => (String::new(), None, Some(source)),
        }
    } else {
        (String::new(), None, None)
    };

    Ok(DownloadFileId {
        file_type: decoded.file_type,
        dc_id: decoded.dc_id,
        id: decoded.id,
        access_hash: decoded.access_hash,
        file_reference: decoded.file_reference,
        thumb_size,
        chat_photo,
        sticker_set,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Golden vectors from an independent implementation of the spec: they
    /// pin the byte layout, the zero-RLE, the padding and the alphabet.
    #[test]
    fn pack_photo_file_id_matches_the_golden_vectors() {
        // file_reference = bytes(range(32)) — zero runs exercise the RLE.
        assert_eq!(
            pack_photo_file_id(
                0x0102_0304_0506_0708,
                0x1122_3344_5566_7788,
                4,
                &[
                    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21,
                    22, 23, 24, 25, 26, 27, 28, 29, 30, 31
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

    /// Profile photo ids, pinned by vectors from Pyrogram's own `FileId`;
    /// they decode back to the owner and size the download needs.
    #[test]
    fn chat_photo_file_ids_match_pyrogram_and_decode() {
        let cases = [
            (
                5253894098511084693,
                2,
                123456789,
                -7539493366264245473,
                false,
                "AQADAgADlTxGpdiU6UgAEAIAAxXNWwcABB_TZ7W6Vl6XAAQeBA",
            ),
            (
                5253894098511084693,
                2,
                123456789,
                -7539493366264245473,
                true,
                "AQADAgADlTxGpdiU6UgAEAMAAxXNWwcABB_TZ7W6Vl6XAAQeBA",
            ),
            (
                42,
                4,
                -1001234567890,
                77,
                true,
                "AQADBAADKgAXAwADLu3E4Rb___9NAAseBA",
            ),
            (42, 1, -12345, 0, false, "AQADAQADKgAXAgADx8________8ADB4E"),
        ];
        for (photo_id, dc_id, chat_id, chat_access_hash, big, packed) in cases {
            assert_eq!(
                pack_chat_photo_file_id(photo_id, dc_id, chat_id, chat_access_hash, big),
                packed
            );
            let decoded = unpack_download_file_id(packed).expect("decodable");
            assert_eq!(decoded.id, photo_id);
            assert_eq!(
                decoded.chat_photo,
                Some(ChatPhotoSource {
                    chat_id,
                    chat_access_hash,
                    big
                })
            );
        }
        assert!(unpack_sendable_file_id(cases[0].5).is_err());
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
            unpack_file_id_of_type(&packed, FILE_TYPE_PHOTO),
            Ok((id, access_hash, file_reference))
        );

        let empty_ref = pack_photo_file_id(-1, -2, 3, b"", "w");
        assert_eq!(
            unpack_file_id_of_type(&empty_ref, FILE_TYPE_PHOTO),
            Ok((-1, -2, Vec::new()))
        );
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
        assert!(unpack_file_id_of_type(&document, FILE_TYPE_PHOTO).is_err());

        // Truncated, web-location, and non-base64 input.
        assert!(unpack_file_id_of_type("A", FILE_TYPE_PHOTO).is_err());
        assert!(unpack_file_id_of_type("", FILE_TYPE_PHOTO).is_err());
        assert!(unpack_file_id_of_type("!!!!", FILE_TYPE_PHOTO).is_err());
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
    /// type check reproduces Pyrogram's mismatch error.
    #[test]
    fn unpack_document_round_trips_and_type_checks() {
        let packed = pack_document_file_id(FILE_TYPE_VIDEO, 42, -43, 4, b"ref\x00");
        assert_eq!(
            unpack_file_id_of_type(&packed, FILE_TYPE_VIDEO),
            Ok((42, -43, b"ref\x00".to_vec()))
        );

        // A video id offered to send_document.
        let err = unpack_file_id_of_type(&packed, FILE_TYPE_DOCUMENT).unwrap_err();
        assert_eq!(
            err.get("message").and_then(|m| m.as_str()),
            Some("Expected DOCUMENT, got VIDEO file id instead")
        );

        // The empty-reference id decodes as well (the doubled trailer is
        // trailing noise to the decoder, like Pyrogram's).
        let empty = pack_document_file_id(FILE_TYPE_ANIMATION, 5, 6, 1, b"");
        assert_eq!(
            unpack_file_id_of_type(&empty, FILE_TYPE_ANIMATION),
            Ok((5, 6, Vec::new()))
        );

        // Garbage and photos are rejected.
        assert!(unpack_file_id_of_type("!!!!", FILE_TYPE_DOCUMENT).is_err());
        let photo = pack_photo_file_id(1, 2, 1, b"r", "x");
        assert!(unpack_file_id_of_type(&photo, FILE_TYPE_DOCUMENT).is_err());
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
        assert_eq!(decoded.dc_id, 2);

        // A document id: empty thumb size ("the file itself").
        let video = pack_document_file_id(FILE_TYPE_VIDEO, 21, 22, 4, b"ref");
        let decoded = unpack_download_file_id(&video).expect("decodable");
        assert_eq!(decoded.file_type, FILE_TYPE_VIDEO);
        assert_eq!(decoded.thumb_size, "");
        assert_eq!(decoded.dc_id, 4);

        // Garbage still rejected.
        assert!(unpack_download_file_id("!!!!").is_err());
    }

    /// The cached-media decoder splits photo and document ids whatever their
    /// concrete type, and refuses the download-only kinds.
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

        // A Telegram Passport file id: download-only too.
        let secure = pack_document_file_id(FILE_TYPE_SECURE, 7, 8, 2, &[]);
        let err = unpack_sendable_file_id(&secure).unwrap_err();
        assert_eq!(
            err.get("message").and_then(|m| m.as_str()),
            Some(format!("This file id can only be used for download: {secure}").as_str())
        );

        // Garbage is the undecodable-file-id payload.
        assert!(unpack_sendable_file_id("!!!!").is_err());
    }

    #[test]
    fn secure_unique_ids_differ_from_document_ones() {
        assert_ne!(pack_secure_unique_id(7), pack_document_unique_id(7));
        let decoded = rle_decode(&b64_urlsafe_decode(&pack_secure_unique_id(7)).unwrap());
        assert_eq!(&decoded[..4], &FILE_UNIQUE_TYPE_SECURE.to_le_bytes());
        assert_eq!(&decoded[4..], &7i64.to_le_bytes());
    }

    /// Runs of 256+ zero bytes take several `00 <count>` pairs instead of
    /// wrapping the count byte.
    #[test]
    fn rle_round_trips_long_zero_runs() {
        for run in [1usize, 254, 255, 256, 600] {
            let mut data = vec![7u8];
            data.extend(std::iter::repeat_n(0u8, run));
            data.push(9);
            assert_eq!(rle_decode(&rle_encode(&data)), data, "run of {run}");
        }
    }
}
