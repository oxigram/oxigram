//! Pure translation functions: grammers types → schema JSON (see DESIGN.md §2.2).
//!
//! Everything here is side-effect free and independent of the client state, so
//! the schema can be unit-tested and golden-filed without a Telegram connection.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_client::update::Update;
use grammers_session::types::PeerKind;
use serde_json::{json, Value};

pub const SCHEMA_VERSION: i32 = 1;

fn versioned(mut v: Value) -> Value {
    if let Value::Object(map) = &mut v {
        map.insert("v".into(), json!(SCHEMA_VERSION));
    }
    v
}

/// A `Peer::User` as schema `user`.
pub fn user_json(user: &User) -> Value {
    versioned(json!({
        "id": user.id().bot_api_dialog_id().unwrap_or(0),
        "is_bot": user.is_bot(),
        "is_self": user.is_self(),
        "first_name": user.first_name(),
        "last_name": user.last_name(),
        "username": user.username(),
    }))
}

/// Any `Peer` as schema `chat` (pyrogram `ChatType` values).
pub fn peer_json(peer: &Peer) -> Value {
    let chat_type = match peer {
        Peer::User(user) => {
            if user.is_bot() {
                "bot"
            } else {
                "private"
            }
        }
        Peer::Group(group) => {
            if group.id().kind() == PeerKind::Channel {
                // channel-backed "group" == megagroup == supergroup
                "supergroup"
            } else {
                "group"
            }
        }
        Peer::Channel(_) => "channel",
    };

    let (title, username, first_name, last_name) = match peer {
        Peer::User(user) => (None, user.username(), user.first_name(), user.last_name()),
        Peer::Group(group) => (group.title(), group.username(), None, None),
        Peer::Channel(channel) => (Some(channel.title()), channel.username(), None, None),
    };

    versioned(json!({
        "id": peer.id().bot_api_dialog_id().unwrap_or(0),
        "type": chat_type,
        "title": title,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
    }))
}

/// A message as schema `message`.
pub fn message_json(message: &Message) -> Value {
    let service = message.action().is_some();
    let media = message.media().is_some();
    let raw_text = message.text();

    // Pyrogram contract: `text` for plain text, `caption` for media captions,
    // `None` for both when this is a service message.
    let (text, caption) = if service {
        (None, None)
    } else if media {
        (
            None,
            if raw_text.is_empty() {
                None
            } else {
                Some(raw_text)
            },
        )
    } else {
        (
            if raw_text.is_empty() {
                None
            } else {
                Some(raw_text)
            },
            None,
        )
    };

    let (from_user, sender_chat) = match message.sender() {
        Some(Peer::User(user)) => (Some(user_json(user)), None),
        // Channel/group senders (anonymous admins, channel posts) map to `sender_chat`.
        Some(peer @ (Peer::Group(_) | Peer::Channel(_))) => (None, Some(peer_json(peer))),
        None => (None, None),
    };

    versioned(json!({
        "id": message.id(),
        "text": text,
        "caption": caption,
        "date": message.date().timestamp(),
        "outgoing": message.outgoing(),
        "service": service,
        "chat": message.peer().map(peer_json),
        "from_user": from_user,
        "sender_chat": sender_chat,
        "reply_to_message_id": message.reply_to_message_id(),
        "media": media,
    }))
}

/// An `Update` as an envelope: `new_message` / `edited_message` / `raw`.
pub fn update_json(update: &Update) -> Value {
    match update {
        Update::NewMessage(message) => {
            versioned(json!({"type": "new_message", "message": message_json(message)}))
        }
        Update::MessageEdited(message) => {
            versioned(json!({"type": "edited_message", "message": message_json(message)}))
        }
        Update::MessageDeleted(_) => versioned(json!({"type": "raw", "name": "message_deleted"})),
        Update::CallbackQuery(_) => versioned(json!({"type": "raw", "name": "callback_query"})),
        Update::InlineQuery(_) => versioned(json!({"type": "raw", "name": "inline_query"})),
        Update::InlineSend(_) => versioned(json!({"type": "raw", "name": "inline_send"})),
        Update::Raw(_) => versioned(json!({"type": "raw", "name": "raw"})),
        _ => versioned(json!({"type": "raw", "name": "raw"})),
    }
}
