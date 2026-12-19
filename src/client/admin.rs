//! Ban/restrict/promote requests shared by the chat-administration methods.

use grammers_session::types::{PeerKind, PeerRef};
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::{invocation_payload, peer_id_invalid, rpc_payload_name, CoreResult};
use crate::client::context::Ctx;

/// Banned rights with everything allowed; a flag set to `true` takes that
/// permission away.
pub(crate) fn all_allowed_banned_rights() -> tl::types::ChatBannedRights {
    tl::types::ChatBannedRights {
        view_messages: false,
        send_messages: false,
        send_media: false,
        send_stickers: false,
        send_gifs: false,
        send_games: false,
        send_inline: false,
        embed_links: false,
        send_polls: false,
        change_info: false,
        invite_users: false,
        pin_messages: false,
        manage_topics: false,
        send_photos: false,
        send_videos: false,
        send_roundvideos: false,
        send_audios: false,
        send_voices: false,
        send_docs: false,
        send_plain: false,
        edit_rank: false,
        send_reactions: false,
        manage_linked_peers: false,
        until_date: 0,
    }
}

/// The media kinds `ChatPermissions` grants one by one (past Pyrogram
/// 2.0.106), each with the banned-rights flag that denies it.
const MEDIA_RIGHTS: [&str; 6] = [
    "can_send_photos",
    "can_send_videos",
    "can_send_video_notes",
    "can_send_audios",
    "can_send_voice_notes",
    "can_send_documents",
];

/// Banned rights from a Pyrogram `ChatPermissions` object (`true` means
/// allowed; a missing key counts as not allowed). The media kinds given one
/// by one fall back to `can_send_media_messages` when left out; with none
/// given, the wire is Pyrogram's. `can_manage_topics` denies topics only
/// when it is given as false.
pub(crate) fn banned_rights_from_permissions(permissions: &Value) -> tl::types::ChatBannedRights {
    let given = |key: &str| permissions.get(key).and_then(Value::as_bool);
    let denied = |key: &str| !given(key).unwrap_or(false);
    let other = denied("can_send_other_messages");
    let media = !denied("can_send_media_messages");
    let mut send_media = !media;
    let mut kinds = [false; 6];
    if MEDIA_RIGHTS.iter().any(|key| given(key).is_some()) {
        for (kind, key) in kinds.iter_mut().zip(MEDIA_RIGHTS) {
            *kind = !given(key).unwrap_or(media);
        }
        // denied as a whole only when every kind is
        send_media = kinds.iter().all(|&denied| denied);
    }
    let [send_photos, send_videos, send_roundvideos, send_audios, send_voices, send_docs] = kinds;
    tl::types::ChatBannedRights {
        send_messages: denied("can_send_messages"),
        send_media,
        send_photos,
        send_videos,
        send_roundvideos,
        send_audios,
        send_voices,
        send_docs,
        manage_topics: given("can_manage_topics") == Some(false),
        send_stickers: other,
        send_gifs: other,
        send_games: other,
        send_inline: other,
        send_polls: denied("can_send_polls"),
        embed_links: denied("can_add_web_page_previews"),
        change_info: denied("can_change_info"),
        invite_users: denied("can_invite_users"),
        pin_messages: denied("can_pin_messages"),
        ..all_allowed_banned_rights()
    }
}

/// Admin rights from a Pyrogram `ChatPrivileges` object (a missing key is a
/// right not granted).
pub(crate) fn admin_rights_from_privileges(privileges: &Value) -> tl::types::ChatAdminRights {
    let enabled = |key: &str| {
        privileges
            .get(key)
            .and_then(Value::as_bool)
            .unwrap_or(false)
    };
    tl::types::ChatAdminRights {
        change_info: enabled("can_change_info"),
        post_messages: enabled("can_post_messages"),
        edit_messages: enabled("can_edit_messages"),
        delete_messages: enabled("can_delete_messages"),
        ban_users: enabled("can_restrict_members"),
        invite_users: enabled("can_invite_users"),
        pin_messages: enabled("can_pin_messages"),
        add_admins: enabled("can_promote_members"),
        anonymous: enabled("is_anonymous"),
        manage_call: enabled("can_manage_video_chats"),
        other: enabled("can_manage_chat"),
        manage_topics: enabled("can_manage_topics"),
        post_stories: enabled("can_post_stories"),
        edit_stories: enabled("can_edit_stories"),
        delete_stories: enabled("can_delete_stories"),
        ..no_admin_rights()
    }
}

/// Admin rights with every right off.
pub(crate) fn no_admin_rights() -> tl::types::ChatAdminRights {
    tl::types::ChatAdminRights {
        change_info: false,
        post_messages: false,
        edit_messages: false,
        delete_messages: false,
        ban_users: false,
        invite_users: false,
        pin_messages: false,
        add_admins: false,
        anonymous: false,
        manage_call: false,
        other: false,
        manage_topics: false,
        post_stories: false,
        edit_stories: false,
        delete_stories: false,
        manage_direct_messages: false,
        manage_ranks: false,
        manage_linked_peers: false,
        manage_welcome_messages: false,
    }
}

/// Apply banned rights: `channels.editBanned` for supergroups/channels; for
/// basic groups only a full ban is possible, as `messages.deleteChatUser`.
/// Returns Telegram's reply (with the service message a kick produces, and
/// the chat).
pub(crate) async fn edit_banned_raw(
    ctx: &Ctx,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatBannedRights,
) -> CoreResult<tl::enums::Updates> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = ctx
                .client
                .invoke(&tl::functions::channels::EditBanned {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                    banned_rights: tl::enums::ChatBannedRights::Rights(rights),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_updates(&updates).await;
            Ok(updates)
        }
        PeerKind::Chat => {
            if rights.view_messages {
                let updates = ctx
                    .client
                    .invoke(&tl::functions::messages::DeleteChatUser {
                        chat_id: chat_ref.into(),
                        user_id: user_ref.into(),
                        revoke_history: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                ctx.ingest_updates(&updates).await;
                Ok(updates)
            } else {
                Err(rpc_payload_name(400, "CHAT_INVALID", None))
            }
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}

/// Promote or demote: `channels.editAdmin` for supergroups/channels (with an
/// empty rank), `messages.editChatAdmin` for basic groups.
pub(crate) async fn edit_admin_raw(
    ctx: &Ctx,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatAdminRights,
) -> CoreResult<()> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = ctx
                .client
                .invoke(&tl::functions::channels::EditAdmin {
                    channel: chat_ref.into(),
                    user_id: user_ref.into(),
                    admin_rights: tl::enums::ChatAdminRights::Rights(rights),
                    rank: Some(String::new()),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_updates(&updates).await;
            Ok(())
        }
        PeerKind::Chat => {
            // Basic groups have no granular rights: any right makes an admin.
            let promote = rights.anonymous
                || rights.change_info
                || rights.post_messages
                || rights.edit_messages
                || rights.delete_messages
                || rights.ban_users
                || rights.invite_users
                || rights.pin_messages
                || rights.add_admins
                || rights.manage_call;
            let _ = ctx
                .client
                .invoke(&tl::functions::messages::EditChatAdmin {
                    chat_id: chat_ref.into(),
                    user_id: user_ref.into(),
                    is_admin: promote,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            Ok(())
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn permissions_map_onto_banned_rights() {
        let rights = banned_rights_from_permissions(&json!({
            "can_send_messages": true,
            "can_send_other_messages": false,
            "can_pin_messages": true,
        }));
        assert!(!rights.send_messages);
        assert!(!rights.pin_messages);
        // "other messages" covers stickers, GIFs, games and inline bots
        assert!(rights.send_stickers && rights.send_gifs && rights.send_games);
        assert!(rights.send_inline);
        // missing keys are not allowed
        assert!(rights.send_media && rights.send_polls && rights.embed_links);
        assert!(rights.change_info && rights.invite_users);
        // never a ban, never expiring
        assert!(!rights.view_messages);
        assert_eq!(rights.until_date, 0);
        // Pyrogram's wire: no media kind flags, and topics left alone
        assert!(!rights.send_photos && !rights.send_docs && !rights.manage_topics);
    }

    #[test]
    fn media_kinds_fall_back_to_media_messages() {
        let rights = banned_rights_from_permissions(&json!({
            "can_send_media_messages": true,
            "can_send_videos": false,
            "can_manage_topics": false,
        }));
        assert!(rights.send_videos && rights.manage_topics);
        assert!(!rights.send_photos && !rights.send_docs && !rights.send_voices);
        assert!(!rights.send_media);

        let only_photos = banned_rights_from_permissions(&json!({"can_send_photos": true}));
        assert!(!only_photos.send_photos && !only_photos.send_media);
        assert!(only_photos.send_videos && only_photos.send_roundvideos);
        assert!(only_photos.send_audios && only_photos.send_voices && only_photos.send_docs);

        let none = banned_rights_from_permissions(&json!({"can_send_photos": false}));
        assert!(none.send_media && none.send_photos && none.send_docs);
    }
}
