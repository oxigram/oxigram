//! Pure translation functions: grammers types → schema JSON (see DESIGN.md §2.2).
//!
//! Everything here is side-effect free and independent of the client state, so
//! the schema can be unit-tested and golden-filed without a Telegram connection.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_client::update::{CallbackQuery, InlineQuery, Update};
use grammers_session::types::PeerKind;
use grammers_tl_types as tl;
use serde_json::{json, Value};

pub const SCHEMA_VERSION: i32 = 1;

/// Pyrogram `ChatMemberStatus` values.
pub const MEMBER_STATUS_CREATOR: &str = "creator";
pub const MEMBER_STATUS_ADMIN: &str = "administrator";
pub const MEMBER_STATUS_MEMBER: &str = "member";
pub const MEMBER_STATUS_RESTRICTED: &str = "restricted";
pub const MEMBER_STATUS_LEFT: &str = "left";
pub const MEMBER_STATUS_BANNED: &str = "kicked";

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
        "language_code": user.lang_code(),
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

/// An `Update` as an envelope: `new_message` / `edited_message` / `callback_query`
/// / `inline_query` / `raw`.
pub fn update_json(update: &Update) -> Value {
    match update {
        Update::NewMessage(message) => {
            versioned(json!({"type": "new_message", "message": message_json(message)}))
        }
        Update::MessageEdited(message) => {
            versioned(json!({"type": "edited_message", "message": message_json(message)}))
        }
        Update::CallbackQuery(query) => versioned(json!({
            "type": "callback_query",
            "callback_query": callback_query_json(query),
        })),
        Update::InlineQuery(query) => versioned(json!({
            "type": "inline_query",
            "inline_query": inline_query_json(query),
        })),
        Update::MessageDeleted(_) => versioned(json!({"type": "raw", "name": "message_deleted"})),
        Update::InlineSend(_) => versioned(json!({"type": "raw", "name": "inline_send"})),
        Update::Raw(_) => versioned(json!({"type": "raw", "name": "raw"})),
        _ => versioned(json!({"type": "raw", "name": "raw"})),
    }
}

/// A `CallbackQuery` update as schema `callback_query`.
pub fn callback_query_json(query: &CallbackQuery) -> Value {
    let from_user = match query.sender() {
        Some(Peer::User(user)) => Some(user_json(user)),
        _ => None,
    };
    let chat = query.peer().map(peer_json);

    let (id, message_id, data) = match &query.raw {
        tl::enums::Update::BotCallbackQuery(update) => (
            update.query_id,
            Some(update.msg_id),
            update.data.clone().unwrap_or_default(),
        ),
        tl::enums::Update::InlineBotCallbackQuery(update) => (
            update.query_id,
            None,
            update.data.clone().unwrap_or_default(),
        ),
        _ => (0, None, Vec::new()),
    };

    versioned(json!({
        "id": id,
        "from_user": from_user,
        "chat": chat,
        "message_id": message_id,
        "data": String::from_utf8_lossy(&data),
    }))
}

/// An `InlineQuery` update as schema `inline_query`.
pub fn inline_query_json(query: &InlineQuery) -> Value {
    let from_user = query.sender().map(user_json);

    versioned(json!({
        "id": query.query_id(),
        "from_user": from_user,
        "query": query.text(),
        "offset": query.offset(),
    }))
}

/// A raw TL user as schema `user` (used when only the raw object is at hand,
/// e.g. inside participant listings).
pub fn raw_user_json(user: &tl::enums::User) -> Value {
    match user {
        tl::enums::User::User(u) => versioned(json!({
            "id": u.id,
            "is_bot": u.bot,
            "is_deleted": u.deleted,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "username": u.username,
            "language_code": u.lang_code,
            "is_verified": u.verified,
        })),
        tl::enums::User::Empty(empty) => versioned(json!({
            "id": empty.id,
            "is_bot": false,
            "is_deleted": true,
            "first_name": None::<String>,
            "last_name": None::<String>,
            "username": None::<String>,
            "language_code": None::<String>,
            "is_verified": false,
        })),
    }
}

/// Admin rights as schema `privileges` (pyrogram `ChatPrivileges`).
pub fn admin_rights_json(rights: &tl::enums::ChatAdminRights) -> Value {
    let tl::enums::ChatAdminRights::Rights(rights) = rights;
    json!({
        "can_change_info": rights.change_info,
        "can_post_messages": rights.post_messages,
        "can_edit_messages": rights.edit_messages,
        "can_delete_messages": rights.delete_messages,
        "can_restrict_members": rights.ban_users,
        "can_invite_users": rights.invite_users,
        "can_pin_messages": rights.pin_messages,
        "can_promote_members": rights.add_admins,
        "is_anonymous": rights.anonymous,
        "can_manage_video_chats": rights.manage_call,
    })
}

/// Banned rights as schema `banned_rights` (pyrogram `ChatPermissions`
/// inverted: `true` here means the member is *not* allowed to do it).
pub fn banned_rights_json(rights: &tl::enums::ChatBannedRights) -> Value {
    let tl::enums::ChatBannedRights::Rights(rights) = rights;
    json!({
        "until_date": rights.until_date,
        "can_send_messages": !rights.send_messages,
        "can_send_media_messages": !rights.send_media,
        "can_send_other_messages": !(rights.send_stickers
            || rights.send_gifs
            || rights.send_games
            || rights.send_inline),
        "can_send_polls": !rights.send_polls,
        "can_add_web_page_previews": !rights.embed_links,
        "can_change_info": !rights.change_info,
        "can_invite_users": !rights.invite_users,
        "can_pin_messages": !rights.pin_messages,
    })
}

fn user_by_id(users: &[tl::enums::User], user_id: i64) -> Value {
    users
        .iter()
        .find(|u| match u {
            tl::enums::User::User(u) => u.id == user_id,
            tl::enums::User::Empty(u) => u.id == user_id,
        })
        .map(raw_user_json)
        .unwrap_or(Value::Null)
}

/// A raw channel participant (supergroup/channel) as schema `chat_member`.
pub fn channel_member_json(
    participant: &tl::enums::ChannelParticipant,
    users: &[tl::enums::User],
) -> Value {
    let (user_id, status, privileges, banned_rights) = match participant {
        tl::enums::ChannelParticipant::Creator(p) => (
            p.user_id,
            MEMBER_STATUS_CREATOR,
            admin_rights_json(&p.admin_rights),
            Value::Null,
        ),
        tl::enums::ChannelParticipant::Admin(p) => (
            p.user_id,
            MEMBER_STATUS_ADMIN,
            admin_rights_json(&p.admin_rights),
            Value::Null,
        ),
        tl::enums::ChannelParticipant::Participant(p) => {
            (p.user_id, MEMBER_STATUS_MEMBER, Value::Null, Value::Null)
        }
        tl::enums::ChannelParticipant::ParticipantSelf(p) => {
            (p.user_id, MEMBER_STATUS_MEMBER, Value::Null, Value::Null)
        }
        tl::enums::ChannelParticipant::Banned(p) => {
            let user_id = match &p.peer {
                tl::enums::Peer::User(peer) => peer.user_id,
                tl::enums::Peer::Chat(peer) => peer.chat_id,
                tl::enums::Peer::Channel(peer) => peer.channel_id,
            };
            let banned = banned_rights_json(&p.banned_rights);
            let tl::enums::ChatBannedRights::Rights(rights) = &p.banned_rights;
            let status = if rights.view_messages {
                MEMBER_STATUS_BANNED
            } else {
                MEMBER_STATUS_RESTRICTED
            };
            (user_id, status, Value::Null, banned)
        }
        tl::enums::ChannelParticipant::Left(p) => {
            let user_id = match &p.peer {
                tl::enums::Peer::User(peer) => peer.user_id,
                tl::enums::Peer::Chat(peer) => peer.chat_id,
                tl::enums::Peer::Channel(peer) => peer.channel_id,
            };
            (user_id, MEMBER_STATUS_LEFT, Value::Null, Value::Null)
        }
    };

    versioned(json!({
        "status": status,
        "user": user_by_id(users, user_id),
        "privileges": privileges,
        "banned_rights": banned_rights,
    }))
}

/// A raw basic-group participant as schema `chat_member`.
pub fn chat_member_json(
    participant: &tl::enums::ChatParticipant,
    users: &[tl::enums::User],
) -> Value {
    let (user_id, status) = match participant {
        tl::enums::ChatParticipant::Creator(p) => (p.user_id, MEMBER_STATUS_CREATOR),
        tl::enums::ChatParticipant::Admin(p) => (p.user_id, MEMBER_STATUS_ADMIN),
        tl::enums::ChatParticipant::Participant(p) => (p.user_id, MEMBER_STATUS_MEMBER),
    };

    versioned(json!({
        "status": status,
        "user": user_by_id(users, user_id),
        "privileges": Value::Null,
        "banned_rights": Value::Null,
    }))
}
