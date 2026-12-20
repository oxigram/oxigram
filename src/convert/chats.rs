//! Users and chats as schema JSON, and the id marking that ties raw
//! peers to Pyrogram's chat ids.

use grammers_client::peer::{Peer, User};
use grammers_session::types::PeerId;
use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// A `Peer::User` as schema `user`.
pub(crate) fn user_json(user: &User) -> Value {
    raw_user_json(&user.raw)
}

/// Any `Peer` as schema `chat` (pyrogram `ChatType` values).
pub(crate) fn peer_json(peer: &Peer) -> Value {
    match peer {
        Peer::User(user) => raw_user_chat_json(&user.raw),
        Peer::Group(group) => raw_chat_json(&group.raw),
        Peer::Channel(channel) => raw_chat_json(&tl::enums::Chat::Channel(channel.raw.clone())),
        Peer::Community(community) => {
            raw_chat_json(&tl::enums::Chat::Community(community.raw.clone()))
        }
    }
}

/// A raw TL user as schema `user`.
pub(crate) fn raw_user_json(user: &tl::enums::User) -> Value {
    match user {
        tl::enums::User::User(u) => {
            let dc_id = u.photo.as_ref().and_then(|photo| match photo {
                tl::enums::UserProfilePhoto::Photo(photo) => Some(photo.dc_id),
                tl::enums::UserProfilePhoto::Empty => None,
            });
            // Pyrogram leaves bots without a status.
            let (status, last_online_date, next_offline_date) = if u.bot {
                (None, None, None)
            } else {
                user_status_fields(u.status.as_ref())
            };
            versioned(json!({
                "id": u.id,
                "is_self": u.is_self,
                "is_contact": u.contact,
                "is_mutual_contact": u.mutual_contact,
                "is_deleted": u.deleted,
                "is_bot": u.bot,
                "is_verified": u.verified,
                "is_restricted": u.restricted,
                "is_scam": u.scam,
                "is_fake": u.fake,
                "is_support": u.support,
                "is_premium": u.premium,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "status": status,
                "last_online_date": last_online_date,
                "next_offline_date": next_offline_date,
                "username": u.username,
                "language_code": u.lang_code,
                "emoji_status": profile::emoji_status_json(u.emoji_status.as_ref()),
                "dc_id": dc_id,
                "phone_number": u.phone,
                "photo": profile::user_photo_json(u),
                "restrictions": profile::restrictions_json(u.restriction_reason.as_deref()),
            }))
        }
        tl::enums::User::Empty(empty) => versioned(json!({
            "id": empty.id,
            "is_bot": false,
            "is_deleted": true,
            "first_name": None::<String>,
            "last_name": None::<String>,
            "username": None::<String>,
            "language_code": None::<String>,
            "is_verified": false,
            "dc_id": None::<i32>,
        })),
    }
}

pub(crate) fn find_user(users: &[tl::enums::User], user_id: i64) -> Option<&tl::enums::User> {
    users.iter().find(|u| u.id() == user_id)
}

pub(crate) fn find_chat(chats: &[tl::enums::Chat], chat_id: i64) -> Option<&tl::enums::Chat> {
    chats.iter().find(|c| c.id() == chat_id)
}

pub(crate) fn marked_user_id(id: i64) -> i64 {
    PeerId::user_unchecked(id).bot_api_dialog_id_unchecked()
}

pub(crate) fn marked_chat_id(id: i64) -> i64 {
    PeerId::chat_unchecked(id).bot_api_dialog_id_unchecked()
}

pub(crate) fn marked_channel_id(id: i64) -> i64 {
    PeerId::channel_unchecked(id).bot_api_dialog_id_unchecked()
}

/// A schema `chat` with only id and type, for peers the reply did not include.
pub(crate) fn chat_json_stub(id: i64, chat_type: &str) -> Value {
    versioned(json!({
        "id": id,
        "type": chat_type,
        "title": None::<String>,
        "username": None::<String>,
        "first_name": None::<String>,
        "last_name": None::<String>,
    }))
}

/// A raw TL user as schema `chat` (a private conversation).
pub(crate) fn raw_user_chat_json(user: &tl::enums::User) -> Value {
    let tl::enums::User::User(u) = user else {
        let tl::enums::User::Empty(empty) = user else {
            unreachable!("users are full or empty")
        };
        return chat_json_stub(marked_user_id(empty.id), "private");
    };
    let dc_id = u.photo.as_ref().and_then(|photo| match photo {
        tl::enums::UserProfilePhoto::Photo(photo) => Some(photo.dc_id),
        tl::enums::UserProfilePhoto::Empty => None,
    });
    versioned(json!({
        "id": marked_user_id(u.id),
        "type": if u.bot { "bot" } else { "private" },
        "is_verified": u.verified,
        "is_restricted": u.restricted,
        "is_scam": u.scam,
        "is_fake": u.fake,
        "is_support": u.support,
        "title": None::<String>,
        "username": u.username,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "photo": profile::user_photo_json(u),
        "restrictions": profile::restrictions_json(u.restriction_reason.as_deref()),
        "dc_id": dc_id,
    }))
}

/// A raw TL chat (basic group, channel, supergroup) as schema `chat`.
pub(crate) fn raw_chat_json(chat: &tl::enums::Chat) -> Value {
    let photo_dc = |photo: &tl::enums::ChatPhoto| match photo {
        tl::enums::ChatPhoto::Photo(photo) => Some(photo.dc_id),
        tl::enums::ChatPhoto::Empty => None,
    };
    let permissions = |rights: &Option<tl::enums::ChatBannedRights>| {
        rights.as_ref().map_or(Value::Null, banned_rights_json)
    };
    match chat {
        tl::enums::Chat::Chat(c) => {
            let id = marked_chat_id(c.id);
            versioned(json!({
                "id": id,
                "type": "group",
                "title": c.title,
                "is_creator": c.creator,
                "photo": profile::group_photo_json(&c.photo, id, 0),
                "permissions": permissions(&c.default_banned_rights),
                "members_count": c.participants_count,
                "dc_id": photo_dc(&c.photo),
                "has_protected_content": c.noforwards,
                "username": None::<String>,
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::Channel(c) => {
            let id = marked_channel_id(c.id);
            versioned(json!({
                "id": id,
                "type": if c.megagroup { "supergroup" } else { "channel" },
                "is_verified": c.verified,
                "is_restricted": c.restricted,
                "is_creator": c.creator,
                "is_scam": c.scam,
                "is_fake": c.fake,
                "title": c.title,
                "username": c.username,
                "photo": profile::group_photo_json(&c.photo, id, c.access_hash.unwrap_or(0)),
                "restrictions": profile::restrictions_json(c.restriction_reason.as_deref()),
                "permissions": permissions(&c.default_banned_rights),
                "members_count": c.participants_count,
                "dc_id": photo_dc(&c.photo),
                "has_protected_content": c.noforwards,
                "is_forum": c.forum.then_some(true),
                "is_direct_messages": c.monoforum.then_some(true),
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::Forbidden(c) => versioned(json!({
            "id": marked_chat_id(c.id),
            "type": "group",
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        tl::enums::Chat::ChannelForbidden(c) => versioned(json!({
            "id": marked_channel_id(c.id),
            "type": if c.megagroup { "supergroup" } else { "channel" },
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        // Pyrogram has no chat type for communities (containers of linked
        // chats in the channel id space); the closest is a channel.
        tl::enums::Chat::Community(c) => {
            let id = marked_channel_id(c.id);
            versioned(json!({
                "id": id,
                "type": "channel",
                "is_creator": c.creator,
                "title": c.title,
                "photo": profile::group_photo_json(&c.photo, id, c.access_hash.unwrap_or(0)),
                "permissions": permissions(&c.default_banned_rights),
                "dc_id": photo_dc(&c.photo),
                "username": None::<String>,
                "first_name": None::<String>,
                "last_name": None::<String>,
            }))
        }
        tl::enums::Chat::CommunityForbidden(c) => versioned(json!({
            "id": marked_channel_id(c.id),
            "type": "channel",
            "title": c.title,
            "username": None::<String>,
            "first_name": None::<String>,
            "last_name": None::<String>,
        })),
        tl::enums::Chat::Empty(c) => chat_json_stub(marked_chat_id(c.id), "group"),
    }
}

/// A raw message's chat, looked up in the reply's user/chat lists (a stub
/// when missing).
pub(crate) fn raw_peer_chat_json(
    peer: &tl::enums::Peer,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match peer {
        tl::enums::Peer::User(p) => find_user(users, p.user_id)
            .map(raw_user_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_user_id(p.user_id), "private")),
        tl::enums::Peer::Chat(p) => find_chat(chats, p.chat_id)
            .map(raw_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_chat_id(p.chat_id), "group")),
        tl::enums::Peer::Channel(p) => find_chat(chats, p.channel_id)
            .map(raw_chat_json)
            .unwrap_or_else(|| chat_json_stub(marked_channel_id(p.channel_id), "channel")),
    }
}

/// A raw message sender as `(from_user, sender_chat)`: users go to the
/// first, groups and channels (anonymous admins, channel posts) the second.
pub(crate) fn raw_sender_json(
    from_id: Option<&tl::enums::Peer>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> (Value, Value) {
    match from_id {
        Some(tl::enums::Peer::User(p)) => (
            find_user(users, p.user_id)
                .map(raw_user_json)
                .unwrap_or(Value::Null),
            Value::Null,
        ),
        Some(tl::enums::Peer::Chat(p)) => (
            Value::Null,
            find_chat(chats, p.chat_id)
                .map(raw_chat_json)
                .unwrap_or_else(|| chat_json_stub(marked_chat_id(p.chat_id), "group")),
        ),
        Some(tl::enums::Peer::Channel(p)) => (
            Value::Null,
            find_chat(chats, p.channel_id)
                .map(raw_chat_json)
                .unwrap_or_else(|| chat_json_stub(marked_channel_id(p.channel_id), "channel")),
        ),
        None => (Value::Null, Value::Null),
    }
}

/// A user from the reply's list, or a stub with just the id (live updates
/// do not expose their users).
pub(crate) fn user_or_stub(users: &[tl::enums::User], user_id: i64) -> Value {
    find_user(users, user_id)
        .map(raw_user_json)
        .unwrap_or_else(|| versioned(json!({"id": user_id})))
}
