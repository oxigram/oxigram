//! Admin log events as schema `chat_event` (Pyrogram's `ChatEvent`): the
//! event's actor, its `ChatEventAction` value and the fields that action
//! sets.

use grammers_tl_types as tl;
use serde_json::{Map, Value, json};

use super::{
    banned_rights_json, channel_member_json, find_chat, invite_link_json, marked_channel_id,
    photo_json_from_photo, raw_chat_json, raw_message_json, user_or_stub, versioned,
};

/// One admin log event as schema `chat_event`. An action Pyrogram has no
/// value for is `"unknown"`, with its TL name in `raw_action`.
pub(crate) fn chat_event_json(
    event: &tl::enums::ChannelAdminLogEvent,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    use tl::enums::ChannelAdminLogEventAction as A;
    let tl::enums::ChannelAdminLogEvent::Event(event) = event;
    let message = |message: &tl::enums::Message| raw_message_json(message, users, chats);
    let member = |participant: &tl::enums::ChannelParticipant| {
        channel_member_json(participant, users, chats)
    };
    let photo = |photo: &tl::enums::Photo| match photo {
        tl::enums::Photo::Photo(photo) => photo_json_from_photo(photo, None),
        tl::enums::Photo::Empty(_) => None,
    };
    let linked = |channel_id: i64| {
        find_chat(chats, channel_id)
            .map(raw_chat_json)
            .unwrap_or_else(|| json!({"id": marked_channel_id(channel_id), "type": "supergroup"}))
    };
    let link = |invite: &tl::enums::ExportedChatInvite| invite_link_json(invite, Some(users));

    let mut fields = Map::new();
    let mut set = |key: &str, value: Value| {
        fields.insert(key.to_string(), value);
    };
    let action = match &event.action {
        A::ChangeAbout(a) => {
            set("old_description", json!(a.prev_value));
            set("new_description", json!(a.new_value));
            "description_changed"
        }
        A::ChangeHistoryTtl(a) => {
            set("old_history_ttl", json!(a.prev_value));
            set("new_history_ttl", json!(a.new_value));
            "history_ttl_changed"
        }
        A::ChangeLinkedChat(a) => {
            set("old_linked_chat", linked(a.prev_value));
            set("new_linked_chat", linked(a.new_value));
            "linked_chat_changed"
        }
        A::ChangePhoto(a) => {
            set("old_photo", json!(photo(&a.prev_photo)));
            set("new_photo", json!(photo(&a.new_photo)));
            "photo_changed"
        }
        A::ChangeTitle(a) => {
            set("old_title", json!(a.prev_value));
            set("new_title", json!(a.new_value));
            "title_changed"
        }
        A::ChangeUsername(a) => {
            set("old_username", json!(a.prev_value));
            set("new_username", json!(a.new_value));
            "username_changed"
        }
        A::DefaultBannedRights(a) => {
            set(
                "old_chat_permissions",
                banned_rights_json(&a.prev_banned_rights),
            );
            set(
                "new_chat_permissions",
                banned_rights_json(&a.new_banned_rights),
            );
            "chat_permissions_changed"
        }
        A::DeleteMessage(a) => {
            set("deleted_message", message(&a.message));
            "message_deleted"
        }
        A::EditMessage(a) => {
            set("old_message", message(&a.prev_message));
            set("new_message", message(&a.new_message));
            "message_edited"
        }
        A::ParticipantInvite(a) => {
            set("invited_member", member(&a.participant));
            "member_invited"
        }
        A::ParticipantToggleAdmin(a) => {
            set("old_administrator_privileges", member(&a.prev_participant));
            set("new_administrator_privileges", member(&a.new_participant));
            "administrator_privileges_changed"
        }
        A::ParticipantToggleBan(a) => {
            set("old_member_permissions", member(&a.prev_participant));
            set("new_member_permissions", member(&a.new_participant));
            "member_permissions_changed"
        }
        A::StopPoll(a) => {
            set("stopped_poll", message(&a.message));
            "poll_stopped"
        }
        A::ParticipantJoin => "member_joined",
        A::ParticipantLeave => "member_left",
        A::ToggleInvites(a) => {
            set("invites_enabled", json!(a.new_value));
            "invites_enabled"
        }
        A::TogglePreHistoryHidden(a) => {
            set("history_hidden", json!(a.new_value));
            "history_hidden"
        }
        A::ToggleSignatures(a) => {
            set("signatures_enabled", json!(a.new_value));
            "signatures_enabled"
        }
        A::ToggleSlowMode(a) => {
            set("old_slow_mode", json!(a.prev_value));
            set("new_slow_mode", json!(a.new_value));
            "slow_mode_changed"
        }
        A::UpdatePinned(a) => {
            let pinned = matches!(&a.message, tl::enums::Message::Message(m) if m.pinned);
            if pinned {
                set("pinned_message", message(&a.message));
                "message_pinned"
            } else {
                set("unpinned_message", message(&a.message));
                "message_unpinned"
            }
        }
        A::ExportedInviteEdit(a) => {
            set("old_invite_link", json!(link(&a.prev_invite)));
            set("new_invite_link", json!(link(&a.new_invite)));
            "invite_link_edited"
        }
        A::ExportedInviteRevoke(a) => {
            set("revoked_invite_link", json!(link(&a.invite)));
            "invite_link_revoked"
        }
        A::ExportedInviteDelete(a) => {
            set("deleted_invite_link", json!(link(&a.invite)));
            "invite_link_deleted"
        }
        other => {
            use tl::Serializable as _;
            let bytes = other.to_bytes();
            let id = u32::from_le_bytes(bytes[..4].try_into().expect("a constructor id"));
            set("raw_action", json!(tl::name_for_id(id)));
            "unknown"
        }
    };
    fields.insert("id".into(), json!(event.id));
    fields.insert("date".into(), json!(event.date));
    fields.insert("user".into(), user_or_stub(users, event.user_id));
    fields.insert("action".into(), json!(action));
    versioned(Value::Object(fields))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn event(action: tl::enums::ChannelAdminLogEventAction) -> tl::enums::ChannelAdminLogEvent {
        tl::enums::ChannelAdminLogEvent::Event(tl::types::ChannelAdminLogEvent {
            id: 9,
            date: 100,
            user_id: 42,
            action,
        })
    }

    #[test]
    fn events_name_their_action_and_its_fields() {
        let users = [super::super::tests::raw_user(None)];
        let title = event(tl::enums::ChannelAdminLogEventAction::ChangeTitle(
            tl::types::ChannelAdminLogEventActionChangeTitle {
                prev_value: "a".into(),
                new_value: "b".into(),
            },
        ));
        let value = chat_event_json(&title, &users, &[]);
        assert_eq!(value["action"], "title_changed");
        assert_eq!(
            (value["old_title"].clone(), value["new_title"].clone()),
            (json!("a"), json!("b"))
        );
        assert_eq!(value["user"]["first_name"], "Alice");
        assert_eq!(value["id"], 9);

        let joined = chat_event_json(
            &event(tl::enums::ChannelAdminLogEventAction::ParticipantJoin),
            &users,
            &[],
        );
        assert_eq!(joined["action"], "member_joined");

        let slow = chat_event_json(
            &event(tl::enums::ChannelAdminLogEventAction::ToggleSlowMode(
                tl::types::ChannelAdminLogEventActionToggleSlowMode {
                    prev_value: 0,
                    new_value: 30,
                },
            )),
            &users,
            &[],
        );
        assert_eq!(slow["new_slow_mode"], 30);
    }

    #[test]
    fn banned_and_admin_members_carry_pyrogram_fields() {
        let users = [super::super::tests::raw_user(None)];
        let banned = channel_member_json(
            &tl::enums::ChannelParticipant::Banned(tl::types::ChannelParticipantBanned {
                left: true,
                peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                kicked_by: 42,
                date: 7,
                banned_rights: tl::enums::ChatBannedRights::Rights(tl::types::ChatBannedRights {
                    view_messages: true,
                    until_date: 99,
                    ..crate::client::admin::all_allowed_banned_rights()
                }),
                rank: None,
            }),
            &users,
            &[],
        );
        assert_eq!(banned["status"], "banned");
        assert_eq!(banned["until_date"], 99);
        assert_eq!(banned["joined_date"], 7);
        assert_eq!(banned["is_member"], false);
        assert_eq!(banned["restricted_by"]["id"], 42);
        assert_eq!(banned["permissions"]["can_send_messages"], true);

        let in_channel = channel_member_json(
            &tl::enums::ChannelParticipant::Banned(tl::types::ChannelParticipantBanned {
                left: false,
                peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 5 }),
                kicked_by: 42,
                date: 7,
                banned_rights: tl::enums::ChatBannedRights::Rights(
                    crate::client::admin::all_allowed_banned_rights(),
                ),
                rank: None,
            }),
            &users,
            &[],
        );
        assert!(in_channel["user"].is_null());
        assert_eq!(in_channel["chat"]["id"], -1000000000005_i64);

        let admin = channel_member_json(
            &tl::enums::ChannelParticipant::Admin(tl::types::ChannelParticipantAdmin {
                can_edit: true,
                is_self: false,
                user_id: 42,
                inviter_id: None,
                promoted_by: 42,
                date: 3,
                admin_rights: tl::enums::ChatAdminRights::Rights(
                    crate::client::admin::no_admin_rights(),
                ),
                rank: Some("boss".into()),
            }),
            &users,
            &[],
        );
        assert_eq!(admin["custom_title"], "boss");
        assert_eq!(admin["can_be_edited"], true);
        assert!(admin["invited_by"].is_null());
    }

    #[test]
    fn actions_pyrogram_lacks_are_unknown_with_their_tl_name() {
        let value = chat_event_json(
            &event(tl::enums::ChannelAdminLogEventAction::ToggleNoForwards(
                tl::types::ChannelAdminLogEventActionToggleNoForwards { new_value: true },
            )),
            &[],
            &[],
        );
        assert_eq!(value["action"], "unknown");
        assert_eq!(
            value["raw_action"],
            "channelAdminLogEventActionToggleNoForwards"
        );
    }
}
