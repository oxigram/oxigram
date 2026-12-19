//! Callback and inline queries as schema JSON, and the packed inline
//! message ids Pyrogram exposes.

use grammers_client::peer::Peer;
use grammers_client::update::{CallbackQuery, InlineQuery};
use grammers_tl_types as tl;
use serde_json::{json, Value};

use crate::file_id::b64_urlsafe_encode;

use super::*;

/// A `CallbackQuery` update as schema `callback_query`.
pub(crate) fn callback_query_json(query: &CallbackQuery) -> Value {
    let from_user = match query.sender() {
        Some(Peer::User(user)) => Some(user_json(user)),
        _ => None,
    };
    let chat = query.peer().map(peer_json);

    let (id, chat_instance, message_id, inline_message_id, game_short_name, data) = match &query.raw
    {
        tl::enums::Update::BotCallbackQuery(u) => (
            u.query_id,
            u.chat_instance,
            Some(u.msg_id),
            None,
            &u.game_short_name,
            u.data.as_deref(),
        ),
        tl::enums::Update::InlineBotCallbackQuery(u) => (
            u.query_id,
            u.chat_instance,
            None,
            Some(pack_inline_message_id(&u.msg_id)),
            &u.game_short_name,
            u.data.as_deref(),
        ),
        // grammers only builds callback queries from the two above.
        _ => return Value::Null,
    };

    let mut value = json!({
        "id": id.to_string(),
        "from_user": from_user,
        "chat": chat,
        "chat_instance": chat_instance.to_string(),
        "message_id": message_id,
        "inline_message_id": inline_message_id,
        "game_short_name": game_short_name,
        "data": Value::Null,
    });
    // Non-UTF-8 data travels as base64 (`data_b64`); Pyrogram keeps it as bytes.
    if let Some(data) = data {
        match std::str::from_utf8(data) {
            Ok(text) => value["data"] = json!(text),
            Err(_) => value["data_b64"] = json!(b64_urlsafe_encode(data)),
        }
    }
    versioned(value)
}

/// The Bot API's string form of an inline message id: its fields packed
/// little-endian, URL-safe base64 without padding.
pub(crate) fn pack_inline_message_id(id: &tl::enums::InputBotInlineMessageId) -> String {
    let mut packed = Vec::with_capacity(28);
    match id {
        tl::enums::InputBotInlineMessageId::Id(id) => {
            packed.extend_from_slice(&id.dc_id.to_le_bytes());
            packed.extend_from_slice(&id.id.to_le_bytes());
            packed.extend_from_slice(&id.access_hash.to_le_bytes());
        }
        tl::enums::InputBotInlineMessageId::Id64(id) => {
            packed.extend_from_slice(&id.dc_id.to_le_bytes());
            packed.extend_from_slice(&id.owner_id.to_le_bytes());
            packed.extend_from_slice(&id.id.to_le_bytes());
            packed.extend_from_slice(&id.access_hash.to_le_bytes());
        }
    }
    b64_urlsafe_encode(&packed)
}

/// The inverse of `pack_inline_message_id`; `None` for a string that is not
/// a packed inline message id.
pub(crate) fn unpack_inline_message_id(packed: &str) -> Option<tl::enums::InputBotInlineMessageId> {
    let bytes = crate::file_id::b64_urlsafe_decode(packed)?;
    let i32_at = |at: usize| Some(i32::from_le_bytes(bytes.get(at..at + 4)?.try_into().ok()?));
    let i64_at = |at: usize| Some(i64::from_le_bytes(bytes.get(at..at + 8)?.try_into().ok()?));
    match bytes.len() {
        20 => Some(tl::enums::InputBotInlineMessageId::Id(
            tl::types::InputBotInlineMessageId {
                dc_id: i32_at(0)?,
                id: i64_at(4)?,
                access_hash: i64_at(12)?,
            },
        )),
        24 => Some(tl::enums::InputBotInlineMessageId::Id64(
            tl::types::InputBotInlineMessageId64 {
                dc_id: i32_at(0)?,
                owner_id: i64_at(4)?,
                id: i32_at(12)?,
                access_hash: i64_at(16)?,
            },
        )),
        _ => None,
    }
}

/// An `InlineQuery` update as schema `inline_query`.
pub(crate) fn inline_query_json(query: &InlineQuery) -> Value {
    let from_user = query.sender().map(user_json);
    let (chat_type, location) = match &query.raw {
        tl::enums::Update::BotInlineQuery(raw) => (
            raw.peer_type
                .as_ref()
                .and_then(|peer_type| match peer_type {
                    tl::enums::InlineQueryPeerType::SameBotPm => Some("bot"),
                    tl::enums::InlineQueryPeerType::Pm => Some("private"),
                    tl::enums::InlineQueryPeerType::Chat => Some("group"),
                    tl::enums::InlineQueryPeerType::Megagroup => Some("supergroup"),
                    tl::enums::InlineQueryPeerType::Broadcast => Some("channel"),
                    tl::enums::InlineQueryPeerType::BotPm => None,
                }),
            raw.geo.as_ref().map_or(Value::Null, location_media_json),
        ),
        _ => (None, Value::Null),
    };

    versioned(json!({
        "id": query.query_id().to_string(),
        "from_user": from_user,
        "query": query.text(),
        "offset": query.offset(),
        "chat_type": chat_type,
        "location": location,
    }))
}
