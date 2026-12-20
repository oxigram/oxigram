//! Chat members and their rights as schema JSON (Pyrogram's
//! `ChatMember` and `ChatMemberStatus`).

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

// Pyrogram's `ChatMemberStatus` values.
pub(crate) const MEMBER_STATUS_OWNER: &str = "owner";
pub(crate) const MEMBER_STATUS_ADMIN: &str = "administrator";
pub(crate) const MEMBER_STATUS_MEMBER: &str = "member";
pub(crate) const MEMBER_STATUS_RESTRICTED: &str = "restricted";
pub(crate) const MEMBER_STATUS_LEFT: &str = "left";
pub(crate) const MEMBER_STATUS_BANNED: &str = "banned";
/// Admin rights as schema `privileges` (pyrogram `ChatPrivileges`).
pub(crate) fn admin_rights_json(rights: &tl::enums::ChatAdminRights) -> Value {
    let tl::enums::ChatAdminRights::Rights(rights) = rights;
    json!({
        "can_manage_chat": rights.other,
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
        "can_manage_topics": rights.manage_topics,
        "can_post_stories": rights.post_stories,
        "can_edit_stories": rights.edit_stories,
        "can_delete_stories": rights.delete_stories,
        // past Pyrogram 2.0.106
        "can_manage_direct_messages": rights.manage_direct_messages,
        "can_manage_tags": rights.manage_ranks,
        "can_send_welcome_messages": rights.manage_welcome_messages,
    })
}

/// Banned rights as schema `banned_rights` (Pyrogram's `ChatPermissions`):
/// the wire flags deny, these allow.
pub(crate) fn banned_rights_json(rights: &tl::enums::ChatBannedRights) -> Value {
    let tl::enums::ChatBannedRights::Rights(rights) = rights;
    json!({
        "until_date": rights.until_date,
        "can_send_messages": !rights.send_messages,
        "can_send_media_messages": !rights.send_media,
        // Allowed if any of the four kinds is, as in Pyrogram.
        "can_send_other_messages": !(rights.send_stickers
            && rights.send_gifs
            && rights.send_games
            && rights.send_inline),
        "can_send_polls": !rights.send_polls,
        "can_add_web_page_previews": !rights.embed_links,
        "can_change_info": !rights.change_info,
        "can_invite_users": !rights.invite_users,
        "can_pin_messages": !rights.pin_messages,
        // past Pyrogram 2.0.106: media kinds one by one, and topics
        "can_send_photos": !(rights.send_media || rights.send_photos),
        "can_send_videos": !(rights.send_media || rights.send_videos),
        "can_send_video_notes": !(rights.send_media || rights.send_roundvideos),
        "can_send_audios": !(rights.send_media || rights.send_audios),
        "can_send_voice_notes": !(rights.send_media || rights.send_voices),
        "can_send_documents": !(rights.send_media || rights.send_docs),
        "can_manage_topics": !rights.manage_topics,
        "can_react_to_messages": !rights.send_reactions,
        "can_edit_tag": !rights.edit_rank,
    })
}

/// A raw channel participant (supergroup/channel) as schema `chat_member`,
/// with Pyrogram's `ChatMember` fields; a banned or departed chat (not a
/// user) is the member's `chat`.
pub(crate) fn channel_member_json(
    participant: &tl::enums::ChannelParticipant,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let user = |id: i64| find_user(users, id).map_or(Value::Null, raw_user_json);
    let peer_user_or_chat = |peer: &tl::enums::Peer| match peer {
        tl::enums::Peer::User(p) => (user(p.user_id), Value::Null),
        other => (Value::Null, raw_peer_chat_json(other, users, chats)),
    };
    let fields = match participant {
        tl::enums::ChannelParticipant::Creator(p) => json!({
            "status": MEMBER_STATUS_OWNER,
            "user": user(p.user_id),
            "custom_title": p.rank,
            "privileges": admin_rights_json(&p.admin_rights),
        }),
        tl::enums::ChannelParticipant::Admin(p) => json!({
            "status": MEMBER_STATUS_ADMIN,
            "user": user(p.user_id),
            "joined_date": p.date,
            "promoted_by": user(p.promoted_by),
            "invited_by": p.inviter_id.map_or(Value::Null, user),
            "custom_title": p.rank,
            "can_be_edited": p.can_edit,
            "privileges": admin_rights_json(&p.admin_rights),
        }),
        tl::enums::ChannelParticipant::Participant(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
            // past Pyrogram 2.0.106
            "tag": p.rank,
            "subscription_until_date": p.subscription_until_date,
        }),
        tl::enums::ChannelParticipant::ParticipantSelf(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
            // past Pyrogram 2.0.106
            "tag": p.rank,
            "subscription_until_date": p.subscription_until_date,
        }),
        tl::enums::ChannelParticipant::Banned(p) => {
            let tl::enums::ChatBannedRights::Rights(rights) = &p.banned_rights;
            let (member_user, member_chat) = peer_user_or_chat(&p.peer);
            let permissions = banned_rights_json(&p.banned_rights);
            json!({
                "status": if rights.view_messages {
                    MEMBER_STATUS_BANNED
                } else {
                    MEMBER_STATUS_RESTRICTED
                },
                "user": member_user,
                "chat": member_chat,
                "until_date": rights.until_date,
                "joined_date": p.date,
                "is_member": !p.left,
                "restricted_by": user(p.kicked_by),
                "permissions": permissions,
                "banned_rights": permissions,
                // past Pyrogram 2.0.106: a restricted member's tag
                "tag": if rights.view_messages { None } else { p.rank.as_ref() },
            })
        }
        tl::enums::ChannelParticipant::Left(p) => {
            let (member_user, member_chat) = peer_user_or_chat(&p.peer);
            json!({"status": MEMBER_STATUS_LEFT, "user": member_user, "chat": member_chat})
        }
    };
    versioned(fields)
}

/// A raw basic-group participant as schema `chat_member`.
pub(crate) fn chat_member_json(
    participant: &tl::enums::ChatParticipant,
    users: &[tl::enums::User],
) -> Value {
    let user = |id: i64| find_user(users, id).map_or(Value::Null, raw_user_json);
    let fields = match participant {
        tl::enums::ChatParticipant::Creator(p) => json!({
            "status": MEMBER_STATUS_OWNER,
            "user": user(p.user_id),
        }),
        tl::enums::ChatParticipant::Admin(p) => json!({
            "status": MEMBER_STATUS_ADMIN,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
        }),
        tl::enums::ChatParticipant::Participant(p) => json!({
            "status": MEMBER_STATUS_MEMBER,
            "user": user(p.user_id),
            "joined_date": p.date,
            "invited_by": user(p.inviter_id),
            // past Pyrogram 2.0.106
            "tag": p.rank,
        }),
    };
    versioned(fields)
}
