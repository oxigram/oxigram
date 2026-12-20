//! The profile parts of users and chats: their photo (as Pyrogram's
//! `ChatPhoto` file ids), restriction reasons and emoji status.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::{pack_chat_photo_file_id, pack_document_unique_id};

/// A profile photo as schema `chat_photo`: small and big file ids that
/// download it from its owner (`chat_id` is the owner's marked id), and
/// their unique ids.
pub(crate) fn chat_photo_json(photo_id: i64, dc_id: i32, chat_id: i64, access_hash: i64) -> Value {
    let unique_id = pack_document_unique_id(photo_id);
    json!({
        "small_file_id": pack_chat_photo_file_id(photo_id, dc_id, chat_id, access_hash, false),
        "small_photo_unique_id": unique_id,
        "big_file_id": pack_chat_photo_file_id(photo_id, dc_id, chat_id, access_hash, true),
        "big_photo_unique_id": unique_id,
    })
}

/// A user's profile photo as schema `chat_photo`, or `null` without one.
pub(crate) fn user_photo_json(user: &tl::types::User) -> Value {
    match &user.photo {
        Some(tl::enums::UserProfilePhoto::Photo(photo)) => chat_photo_json(
            photo.photo_id,
            photo.dc_id,
            user.id,
            user.access_hash.unwrap_or(0),
        ),
        _ => Value::Null,
    }
}

/// A group's or channel's photo as schema `chat_photo`, or `null`.
pub(crate) fn group_photo_json(
    photo: &tl::enums::ChatPhoto,
    chat_id: i64,
    access_hash: i64,
) -> Value {
    match photo {
        tl::enums::ChatPhoto::Photo(photo) => {
            chat_photo_json(photo.photo_id, photo.dc_id, chat_id, access_hash)
        }
        tl::enums::ChatPhoto::Empty => Value::Null,
    }
}

/// Restriction reasons as a list of `{"platform", "reason", "text"}`, or
/// `null` when there are none.
pub(crate) fn restrictions_json(reasons: Option<&[tl::enums::RestrictionReason]>) -> Value {
    match reasons {
        Some(reasons) if !reasons.is_empty() => reasons
            .iter()
            .map(|tl::enums::RestrictionReason::Reason(reason)| {
                json!({"platform": reason.platform, "reason": reason.reason, "text": reason.text})
            })
            .collect(),
        _ => Value::Null,
    }
}

/// An emoji status as `{"custom_emoji_id", "until_date"}`, or `null`.
pub(crate) fn emoji_status_json(status: Option<&tl::enums::EmojiStatus>) -> Value {
    match status {
        Some(tl::enums::EmojiStatus::Status(status)) => {
            json!({"custom_emoji_id": status.document_id, "until_date": status.until})
        }
        Some(tl::enums::EmojiStatus::Collectible(status)) => {
            json!({"custom_emoji_id": status.document_id, "until_date": status.until})
        }
        _ => Value::Null,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn profile_photos_pack_small_and_big_ids() {
        let photo = chat_photo_json(42, 4, -1001234567890, 77);
        assert_eq!(photo["big_file_id"], "AQADBAADKgAXAwADLu3E4Rb___9NAAseBA");
        assert_ne!(photo["small_file_id"], photo["big_file_id"]);
        assert_eq!(photo["small_photo_unique_id"], photo["big_photo_unique_id"]);
        assert!(group_photo_json(&tl::enums::ChatPhoto::Empty, -5, 0).is_null());
    }

    #[test]
    fn restrictions_and_emoji_statuses() {
        let reasons = [tl::enums::RestrictionReason::Reason(
            tl::types::RestrictionReason {
                platform: "all".into(),
                reason: "porn".into(),
                text: "t".into(),
            },
        )];
        assert_eq!(
            restrictions_json(Some(&reasons)),
            json!([{"platform": "all", "reason": "porn", "text": "t"}])
        );
        assert!(restrictions_json(Some(&[])).is_null());
        assert!(restrictions_json(None).is_null());
        let status = tl::enums::EmojiStatus::Status(tl::types::EmojiStatus {
            document_id: 9,
            until: Some(100),
        });
        assert_eq!(
            emoji_status_json(Some(&status)),
            json!({"custom_emoji_id": 9, "until_date": 100})
        );
        assert!(emoji_status_json(Some(&tl::enums::EmojiStatus::Empty)).is_null());
    }
}
