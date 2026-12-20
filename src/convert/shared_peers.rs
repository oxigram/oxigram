//! Requesting peers through a reply keyboard (past Pyrogram 2.0.106): the
//! request buttons of received keyboards, and the `users_shared` /
//! `chat_shared` service messages the choice comes back as.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::{
    admin_rights_json, marked_channel_id, marked_chat_id, photo_json_from_photo, raw_peer_marked_id,
};

/// A peer-request button as `request_users`, `request_chat` (the Bot
/// API's `KeyboardButtonRequestUsers` / `KeyboardButtonRequestChat`, the
/// requested fields aside, which received buttons do not carry) or
/// `request_managed_bot` (`KeyboardButtonRequestManagedBot`); `None` for
/// kinds the Bot API has no button for.
pub(crate) fn request_button_json(
    button_id: i32,
    peer_type: &tl::enums::RequestPeerType,
    max_quantity: i32,
) -> Option<(&'static str, Value)> {
    use tl::enums::RequestPeerType as R;
    let rights = |rights: &Option<tl::enums::ChatAdminRights>| {
        rights.as_ref().map_or(Value::Null, admin_rights_json)
    };
    Some(match peer_type {
        R::User(t) => (
            "request_users",
            json!({
                "request_id": button_id,
                "user_is_bot": t.bot,
                "user_is_premium": t.premium,
                "max_quantity": max_quantity,
            }),
        ),
        R::Chat(t) => (
            "request_chat",
            json!({
                "request_id": button_id,
                "chat_is_channel": false,
                "chat_is_forum": t.forum,
                "chat_has_username": t.has_username,
                "chat_is_created": t.creator,
                "user_administrator_rights": rights(&t.user_admin_rights),
                "bot_administrator_rights": rights(&t.bot_admin_rights),
                "bot_is_member": t.bot_participant,
            }),
        ),
        R::Broadcast(t) => (
            "request_chat",
            json!({
                "request_id": button_id,
                "chat_is_channel": true,
                "chat_has_username": t.has_username,
                "chat_is_created": t.creator,
                "user_administrator_rights": rights(&t.user_admin_rights),
                "bot_administrator_rights": rights(&t.bot_admin_rights),
            }),
        ),
        R::CreateBot(t) if t.bot_managed => (
            "request_managed_bot",
            json!({
                "request_id": button_id,
                "suggested_name": t.suggested_name,
                "suggested_username": t.suggested_username,
            }),
        ),
        R::CreateBot(_) => return None,
    })
}

fn photo_value(photo: &Option<tl::enums::Photo>) -> Value {
    match photo {
        Some(tl::enums::Photo::Photo(photo)) => {
            photo_json_from_photo(photo, None).unwrap_or(Value::Null)
        }
        _ => Value::Null,
    }
}

/// The peers a user shared through a request button, as the service kind
/// and its value: `users_shared` (`{"request_id", "users"}`) or
/// `chat_shared` (`{"request_id", "chat_id", ...}`). The bot that asked
/// gets the names, usernames and photos it requested (`detailed`); the
/// user who shared only the ids.
pub(crate) fn shared_peers_fields(
    request_id: i32,
    detailed: Option<&[tl::enums::RequestedPeer]>,
    peers: Option<&[tl::enums::Peer]>,
) -> (&'static str, Value) {
    use tl::enums::RequestedPeer as P;
    let mut users = Vec::new();
    let mut chat = None;
    for peer in detailed.unwrap_or_default() {
        match peer {
            P::User(u) => users.push(json!({
                "user_id": u.user_id,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "username": u.username,
                "photo": photo_value(&u.photo),
            })),
            P::Chat(c) => {
                chat.get_or_insert(json!({
                    "chat_id": marked_chat_id(c.chat_id),
                    "title": c.title,
                    "photo": photo_value(&c.photo),
                }));
            }
            P::Channel(c) => {
                chat.get_or_insert(json!({
                    "chat_id": marked_channel_id(c.channel_id),
                    "title": c.title,
                    "username": c.username,
                    "photo": photo_value(&c.photo),
                }));
            }
        }
    }
    for peer in peers.unwrap_or_default() {
        match peer {
            tl::enums::Peer::User(u) => users.push(json!({"user_id": u.user_id})),
            other => {
                chat.get_or_insert(json!({"chat_id": raw_peer_marked_id(other)}));
            }
        }
    }
    match chat {
        Some(mut chat) if users.is_empty() => {
            chat["request_id"] = json!(request_id);
            ("chat_shared", chat)
        }
        _ => (
            "users_shared",
            json!({"request_id": request_id, "users": users}),
        ),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shared_users_and_chats() {
        let detailed = [tl::enums::RequestedPeer::User(
            tl::types::RequestedPeerUser {
                user_id: 7,
                first_name: Some("Ann".into()),
                last_name: None,
                username: Some("ann".into()),
                photo: None,
            },
        )];
        let (kind, value) = shared_peers_fields(3, Some(&detailed), None);
        assert_eq!(kind, "users_shared");
        assert_eq!(value["request_id"], 3);
        assert_eq!(value["users"][0]["user_id"], 7);
        assert_eq!(value["users"][0]["username"], "ann");

        let channel = [tl::enums::Peer::Channel(tl::types::PeerChannel {
            channel_id: 5,
        })];
        let (kind, value) = shared_peers_fields(4, None, Some(&channel));
        assert_eq!(kind, "chat_shared");
        assert_eq!(
            value,
            json!({"chat_id": -1_000_000_000_005_i64, "request_id": 4})
        );
    }

    #[test]
    fn request_buttons() {
        let user = tl::enums::RequestPeerType::User(tl::types::RequestPeerTypeUser {
            bot: Some(false),
            premium: None,
        });
        let (kind, value) = request_button_json(1, &user, 3).unwrap();
        assert_eq!(kind, "request_users");
        assert_eq!(value["max_quantity"], 3);
        assert_eq!(value["user_is_bot"], false);
        let channel = tl::enums::RequestPeerType::Broadcast(tl::types::RequestPeerTypeBroadcast {
            creator: true,
            has_username: None,
            user_admin_rights: None,
            bot_admin_rights: None,
        });
        let (kind, value) = request_button_json(2, &channel, 1).unwrap();
        assert_eq!(
            (kind, &value["chat_is_channel"]),
            ("request_chat", &json!(true))
        );
        let managed = tl::enums::RequestPeerType::CreateBot(tl::types::RequestPeerTypeCreateBot {
            bot_managed: true,
            suggested_name: Some("Helper".into()),
            suggested_username: None,
        });
        let (kind, value) = request_button_json(6, &managed, 1).unwrap();
        assert_eq!(kind, "request_managed_bot");
        assert_eq!(
            value,
            json!({"request_id": 6, "suggested_name": "Helper", "suggested_username": null})
        );
        // Creating a bot the requester won't manage has no Bot API button.
        let unmanaged =
            tl::enums::RequestPeerType::CreateBot(tl::types::RequestPeerTypeCreateBot {
                bot_managed: false,
                suggested_name: None,
                suggested_username: None,
            });
        assert!(request_button_json(7, &unmanaged, 1).is_none());
    }
}
