//! Ban/restrict/promote requests shared by the chat-administration methods.

use grammers_session::types::{PeerKind, PeerRef};
use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, invocation_payload, peer_id_invalid, rpc_payload_name};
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

/// A Pyrogram `ChatPermissions` as the Python layer passes it: `true`
/// allows, and a missing or null permission was not given.
#[derive(Deserialize, Default)]
#[serde(default)]
pub(crate) struct Permissions {
    can_send_messages: Option<bool>,
    can_send_media_messages: Option<bool>,
    can_send_other_messages: Option<bool>,
    can_send_polls: Option<bool>,
    can_add_web_page_previews: Option<bool>,
    can_change_info: Option<bool>,
    can_invite_users: Option<bool>,
    can_pin_messages: Option<bool>,
    can_manage_topics: Option<bool>,
    can_send_photos: Option<bool>,
    can_send_videos: Option<bool>,
    can_send_video_notes: Option<bool>,
    can_send_audios: Option<bool>,
    can_send_voice_notes: Option<bool>,
    can_send_documents: Option<bool>,
    can_react_to_messages: Option<bool>,
    can_edit_tag: Option<bool>,
}

impl Permissions {
    /// The media kinds `ChatPermissions` grants one by one (past Pyrogram
    /// 2.0.106), in the order of their banned-rights flags.
    fn media_kinds(&self) -> [Option<bool>; 6] {
        [
            self.can_send_photos,
            self.can_send_videos,
            self.can_send_video_notes,
            self.can_send_audios,
            self.can_send_voice_notes,
            self.can_send_documents,
        ]
    }
}

/// Banned rights from a Pyrogram `ChatPermissions` (a permission not given
/// counts as not allowed). The media kinds given one by one fall back to
/// `can_send_media_messages` when left out; with none given, the wire is
/// Pyrogram's. `can_manage_topics`, `can_react_to_messages` and
/// `can_edit_tag` deny only when given as false.
pub(crate) fn banned_rights_from_permissions(
    permissions: &Permissions,
) -> tl::types::ChatBannedRights {
    let denied = |given: Option<bool>| !given.unwrap_or(false);
    let other = denied(permissions.can_send_other_messages);
    let media = !denied(permissions.can_send_media_messages);
    let mut send_media = !media;
    let mut kinds = [false; 6];
    let given = permissions.media_kinds();
    if given.iter().any(Option::is_some) {
        for (kind, given) in kinds.iter_mut().zip(given) {
            *kind = !given.unwrap_or(media);
        }
        // denied as a whole only when every kind is
        send_media = kinds.iter().all(|&denied| denied);
    }
    let [
        send_photos,
        send_videos,
        send_roundvideos,
        send_audios,
        send_voices,
        send_docs,
    ] = kinds;
    tl::types::ChatBannedRights {
        send_messages: denied(permissions.can_send_messages),
        send_media,
        send_photos,
        send_videos,
        send_roundvideos,
        send_audios,
        send_voices,
        send_docs,
        manage_topics: permissions.can_manage_topics == Some(false),
        send_reactions: permissions.can_react_to_messages == Some(false),
        edit_rank: permissions.can_edit_tag == Some(false),
        send_stickers: other,
        send_gifs: other,
        send_games: other,
        send_inline: other,
        send_polls: denied(permissions.can_send_polls),
        embed_links: denied(permissions.can_add_web_page_previews),
        change_info: denied(permissions.can_change_info),
        invite_users: denied(permissions.can_invite_users),
        pin_messages: denied(permissions.can_pin_messages),
        ..all_allowed_banned_rights()
    }
}

/// A Pyrogram `ChatPrivileges` as the Python layer passes it; a missing or
/// null right is not granted.
#[derive(Deserialize, Default)]
#[serde(default)]
pub(crate) struct Privileges {
    can_change_info: Option<bool>,
    can_post_messages: Option<bool>,
    can_edit_messages: Option<bool>,
    can_delete_messages: Option<bool>,
    can_restrict_members: Option<bool>,
    can_invite_users: Option<bool>,
    can_pin_messages: Option<bool>,
    can_promote_members: Option<bool>,
    is_anonymous: Option<bool>,
    can_manage_video_chats: Option<bool>,
    can_manage_chat: Option<bool>,
    can_manage_topics: Option<bool>,
    can_post_stories: Option<bool>,
    can_edit_stories: Option<bool>,
    can_delete_stories: Option<bool>,
    can_manage_direct_messages: Option<bool>,
    can_manage_tags: Option<bool>,
    can_send_welcome_messages: Option<bool>,
}

/// Admin rights from a Pyrogram `ChatPrivileges`.
pub(crate) fn admin_rights_from_privileges(privileges: &Privileges) -> tl::types::ChatAdminRights {
    let on = |right: Option<bool>| right.unwrap_or(false);
    tl::types::ChatAdminRights {
        change_info: on(privileges.can_change_info),
        post_messages: on(privileges.can_post_messages),
        edit_messages: on(privileges.can_edit_messages),
        delete_messages: on(privileges.can_delete_messages),
        ban_users: on(privileges.can_restrict_members),
        invite_users: on(privileges.can_invite_users),
        pin_messages: on(privileges.can_pin_messages),
        add_admins: on(privileges.can_promote_members),
        anonymous: on(privileges.is_anonymous),
        manage_call: on(privileges.can_manage_video_chats),
        other: on(privileges.can_manage_chat),
        manage_topics: on(privileges.can_manage_topics),
        post_stories: on(privileges.can_post_stories),
        edit_stories: on(privileges.can_edit_stories),
        delete_stories: on(privileges.can_delete_stories),
        manage_direct_messages: on(privileges.can_manage_direct_messages),
        manage_ranks: on(privileges.can_manage_tags),
        manage_welcome_messages: on(privileges.can_send_welcome_messages),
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

/// Promote or demote: `channels.editAdmin` for supergroups/channels (keeping
/// the member's current custom title), `messages.editChatAdmin` for basic
/// groups.
pub(crate) async fn edit_admin_raw(
    ctx: &Ctx,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatAdminRights,
) -> CoreResult<()> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            // Read the member first so a promotion or a change of rights
            // keeps their custom title; if they can't be read, send an empty one.
            let rank = match ctx
                .invoke(&tl::functions::channels::GetParticipant {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                })
                .await
            {
                Ok(tl::enums::channels::ChannelParticipant::Participant(reply)) => {
                    ctx.ingest_wire(reply.users, reply.chats).await;
                    participant_rank(&reply.participant)
                }
                Err(_) => None,
            };
            let updates = ctx
                .client
                .invoke(&tl::functions::channels::EditAdmin {
                    channel: chat_ref.into(),
                    user_id: user_ref.into(),
                    admin_rights: tl::enums::ChatAdminRights::Rights(rights),
                    rank: Some(rank.unwrap_or_default()),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_updates(&updates).await;
            Ok(())
        }
        PeerKind::Chat => {
            // Basic groups have no granular rights: any right makes an admin.
            let promote = makes_admin(&rights);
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

/// Whether `rights` make a basic group admin: basic groups have no granular
/// rights, so any right granted, including ones they don't know, promotes.
fn makes_admin(rights: &tl::types::ChatAdminRights) -> bool {
    *rights != no_admin_rights()
}

/// A member's custom title, whatever their status.
fn participant_rank(participant: &tl::enums::ChannelParticipant) -> Option<String> {
    use tl::enums::ChannelParticipant as P;
    match participant {
        P::Participant(p) => p.rank.clone(),
        P::ParticipantSelf(p) => p.rank.clone(),
        P::Creator(p) => p.rank.clone(),
        P::Admin(p) => p.rank.clone(),
        P::Banned(p) => p.rank.clone(),
        P::Left(_) => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    fn banned(permissions: Value) -> tl::types::ChatBannedRights {
        banned_rights_from_permissions(&serde_json::from_value(permissions).unwrap())
    }

    #[test]
    fn permissions_map_onto_banned_rights() {
        let rights = banned(json!({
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
        // Pyrogram's wire: no media kind flags, and topics, reactions and
        // tags left alone
        assert!(!rights.send_photos && !rights.send_docs && !rights.manage_topics);
        assert!(!rights.send_reactions && !rights.edit_rank);
    }

    #[test]
    fn reactions_and_tags_are_denied_only_when_given_as_false() {
        let rights = banned(json!({"can_react_to_messages": false, "can_edit_tag": true}));
        assert!(rights.send_reactions && !rights.edit_rank);
        let privileges: Privileges = serde_json::from_value(json!({
            "can_manage_direct_messages": true,
            "can_manage_tags": true,
            "can_send_welcome_messages": false,
        }))
        .unwrap();
        let rights = admin_rights_from_privileges(&privileges);
        assert!(rights.manage_direct_messages && rights.manage_ranks);
        assert!(!rights.manage_welcome_messages);
    }

    #[test]
    fn any_right_makes_a_basic_group_admin() {
        assert!(!makes_admin(&no_admin_rights()));
        // ChatPrivileges() grants only can_manage_chat
        let default: Privileges = serde_json::from_value(json!({"can_manage_chat": true})).unwrap();
        assert!(makes_admin(&admin_rights_from_privileges(&default)));
        let topics: Privileges =
            serde_json::from_value(json!({"can_manage_topics": true})).unwrap();
        assert!(makes_admin(&admin_rights_from_privileges(&topics)));
        let none: Privileges = serde_json::from_value(json!({"can_manage_chat": false})).unwrap();
        assert!(!makes_admin(&admin_rights_from_privileges(&none)));
    }

    #[test]
    fn promotion_keeps_the_current_custom_title() {
        let admin = tl::enums::ChannelParticipant::Admin(tl::types::ChannelParticipantAdmin {
            can_edit: true,
            is_self: false,
            user_id: 1,
            inviter_id: None,
            promoted_by: 2,
            date: 0,
            admin_rights: tl::enums::ChatAdminRights::Rights(no_admin_rights()),
            rank: Some("Boss".into()),
        });
        assert_eq!(participant_rank(&admin).as_deref(), Some("Boss"));
        let member = tl::enums::ChannelParticipant::Participant(tl::types::ChannelParticipant {
            user_id: 1,
            date: 0,
            subscription_until_date: None,
            rank: None,
        });
        assert_eq!(participant_rank(&member), None);
    }

    #[test]
    fn media_kinds_fall_back_to_media_messages() {
        let rights = banned(json!({
            "can_send_media_messages": true,
            "can_send_videos": false,
            "can_manage_topics": false,
        }));
        assert!(rights.send_videos && rights.manage_topics);
        assert!(!rights.send_photos && !rights.send_docs && !rights.send_voices);
        assert!(!rights.send_media);

        let only_photos = banned(json!({"can_send_photos": true}));
        assert!(!only_photos.send_photos && !only_photos.send_media);
        assert!(only_photos.send_videos && only_photos.send_roundvideos);
        assert!(only_photos.send_audios && only_photos.send_voices && only_photos.send_docs);

        let none = banned(json!({"can_send_photos": false}));
        assert!(none.send_media && none.send_photos && none.send_docs);
    }
}
