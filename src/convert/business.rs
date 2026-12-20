//! Business connections (past Pyrogram 2.0.106): a bot connected to a
//! business account, and the messages of that account's private chats, as
//! schema envelopes.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// The rights a business account gave its bot, as schema
/// `business_bot_rights` (the Bot API's `BusinessBotRights`).
pub(crate) fn business_bot_rights_json(rights: &tl::enums::BusinessBotRights) -> Value {
    let tl::enums::BusinessBotRights::Rights(r) = rights;
    versioned(json!({
        "can_reply": r.reply,
        "can_read_messages": r.read_messages,
        "can_delete_sent_messages": r.delete_sent_messages,
        "can_delete_all_messages": r.delete_received_messages,
        "can_edit_name": r.edit_name,
        "can_edit_bio": r.edit_bio,
        "can_edit_profile_photo": r.edit_profile_photo,
        "can_edit_username": r.edit_username,
        "can_change_gift_settings": r.change_gift_settings,
        "can_view_gifts_and_stars": r.view_gifts,
        "can_convert_gifts_to_stars": r.sell_gifts,
        "can_transfer_and_upgrade_gifts": r.transfer_and_upgrade_gifts,
        "can_transfer_stars": r.transfer_stars,
        "can_manage_stories": r.manage_stories,
    }))
}

/// A bot's connection to a business account as schema `business_connection`
/// (the Bot API's `BusinessConnection`).
pub(crate) fn business_connection_json(
    connection: &tl::enums::BotBusinessConnection,
    users: &[tl::enums::User],
) -> Value {
    let tl::enums::BotBusinessConnection::Connection(c) = connection;
    versioned(json!({
        "id": c.connection_id,
        "user": user_or_stub(users, c.user_id),
        "user_chat_id": marked_user_id(c.user_id),
        "date": c.date,
        "rights": c.rights.as_ref().map(business_bot_rights_json),
        "is_enabled": !c.disabled,
    }))
}

/// A connection made, changed or ended, as envelope `business_connection`.
pub(crate) fn business_connection_update_json(
    update: &tl::types::UpdateBotBusinessConnect,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "business_connection",
        "business_connection": business_connection_json(&update.connection, users),
    }))
}

/// The connection inside the reply to `account.getBotBusinessConnection`.
pub(crate) fn business_connection_from_updates(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users) = match updates {
        tl::enums::Updates::Updates(u) => (&u.updates, &u.users),
        tl::enums::Updates::Combined(u) => (&u.updates, &u.users),
        tl::enums::Updates::UpdateShort(u) => {
            return match &u.update {
                tl::enums::Update::BotBusinessConnect(update) => {
                    Some(business_connection_json(&update.connection, &[]))
                }
                _ => None,
            };
        }
        _ => return None,
    };
    list.iter().find_map(|update| match update {
        tl::enums::Update::BotBusinessConnect(update) => {
            Some(business_connection_json(&update.connection, users))
        }
        _ => None,
    })
}

/// A message of a business account's chat, tagged with the connection it
/// arrived through.
fn business_message_value(
    connection_id: &str,
    message: &tl::enums::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let mut value = raw_message_json(message, users, chats);
    value["business_connection_id"] = json!(connection_id);
    value
}

/// A new or edited message of a connected business account, as envelope
/// `business_message` / `edited_business_message`; `reply_to_message` is
/// the message it replies to, when the update carries it.
fn business_message_envelope(
    kind: &str,
    connection_id: &str,
    message: &tl::enums::Message,
    reply_to_message: Option<&tl::enums::Message>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": kind,
        "message": business_message_value(connection_id, message, users, chats),
        "reply_to_message": reply_to_message
            .map(|reply| business_message_value(connection_id, reply, users, chats)),
    }))
}

/// A new message of a connected business account, as envelope
/// `business_message`.
pub(crate) fn business_message_json(
    update: &tl::types::UpdateBotNewBusinessMessage,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    business_message_envelope(
        "business_message",
        &update.connection_id,
        &update.message,
        update.reply_to_message.as_ref(),
        users,
        chats,
    )
}

/// An edited message of a connected business account, as envelope
/// `edited_business_message`.
pub(crate) fn edited_business_message_json(
    update: &tl::types::UpdateBotEditBusinessMessage,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    business_message_envelope(
        "edited_business_message",
        &update.connection_id,
        &update.message,
        update.reply_to_message.as_ref(),
        users,
        chats,
    )
}

/// Messages deleted from a business account's chat, as envelope
/// `deleted_business_messages`.
pub(crate) fn deleted_business_messages_json(
    update: &tl::types::UpdateBotDeleteBusinessMessage,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": "deleted_business_messages",
        "deleted_business_messages": {
            "business_connection_id": update.connection_id,
            "chat": raw_peer_chat_json(&update.peer, users, chats),
            "message_ids": update.messages,
        },
    }))
}

/// A press of a callback button on a business account's message, as
/// envelope `business_callback_query`: the query (`callback_query`, its
/// `business_connection_id` set) with the message it came from and the
/// message that one replies to, both tagged with the connection.
pub(crate) fn business_callback_query_json(
    update: &tl::types::UpdateBusinessBotCallbackQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let message = business_message_value(&update.connection_id, &update.message, users, chats);
    let mut query = json!({
        "id": update.query_id.to_string(),
        "from_user": user_or_stub(users, update.user_id),
        "chat": message["chat"].clone(),
        "chat_instance": update.chat_instance.to_string(),
        "message_id": message["id"].clone(),
        "inline_message_id": null,
        "game_short_name": null,
        "data": null,
        "business_connection_id": update.connection_id,
    });
    // Non-UTF-8 data travels as base64 (`data_b64`), as in `callback_query`.
    if let Some(data) = update.data.as_deref() {
        match std::str::from_utf8(data) {
            Ok(text) => query["data"] = json!(text),
            Err(_) => query["data_b64"] = json!(crate::file_id::b64_urlsafe_encode(data)),
        }
    }
    let reply_to_message = update
        .reply_to_message
        .as_ref()
        .map(|reply| business_message_value(&update.connection_id, reply, users, chats));
    versioned(json!({
        "type": "business_callback_query",
        "callback_query": versioned(query),
        "message": message,
        "reply_to_message": reply_to_message,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn user(id: i64) -> tl::enums::User {
        let mut user = super::super::tests::raw_user(None);
        if let tl::enums::User::User(u) = &mut user {
            u.id = id;
            u.first_name = Some("Alice".into());
        }
        user
    }

    fn rights() -> tl::enums::BusinessBotRights {
        tl::enums::BusinessBotRights::Rights(tl::types::BusinessBotRights {
            reply: true,
            read_messages: false,
            delete_sent_messages: false,
            delete_received_messages: true,
            edit_name: false,
            edit_bio: false,
            edit_profile_photo: false,
            edit_username: false,
            view_gifts: true,
            sell_gifts: false,
            change_gift_settings: false,
            transfer_and_upgrade_gifts: false,
            transfer_stars: false,
            manage_stories: true,
        })
    }

    #[test]
    fn connections_carry_the_user_rights_and_state() {
        let update = tl::types::UpdateBotBusinessConnect {
            connection: tl::enums::BotBusinessConnection::Connection(
                tl::types::BotBusinessConnection {
                    disabled: true,
                    connection_id: "abc".into(),
                    user_id: 42,
                    dc_id: 2,
                    date: 11,
                    rights: Some(rights()),
                },
            ),
            qts: 1,
        };
        let value = business_connection_update_json(&update, &[user(42)]);
        assert_eq!(value["type"], "business_connection");
        let connection = &value["business_connection"];
        assert_eq!(connection["id"], "abc");
        assert_eq!(connection["user"]["first_name"], "Alice");
        assert_eq!(connection["user_chat_id"], 42);
        assert_eq!(connection["date"], 11);
        assert_eq!(connection["is_enabled"], false);
        let rights = &connection["rights"];
        assert_eq!(rights["can_reply"], true);
        assert_eq!(rights["can_delete_all_messages"], true);
        assert_eq!(rights["can_view_gifts_and_stars"], true);
        assert_eq!(rights["can_manage_stories"], true);
        assert_eq!(rights["can_edit_bio"], false);
    }

    #[test]
    fn get_business_connection_finds_the_connection_in_the_reply() {
        let updates = tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![tl::enums::Update::BotBusinessConnect(
                tl::types::UpdateBotBusinessConnect {
                    connection: tl::enums::BotBusinessConnection::Connection(
                        tl::types::BotBusinessConnection {
                            disabled: false,
                            connection_id: "abc".into(),
                            user_id: 42,
                            dc_id: 2,
                            date: 11,
                            rights: None,
                        },
                    ),
                    qts: 0,
                },
            )],
            users: vec![user(42)],
            chats: vec![],
            date: 0,
            seq: 0,
        });
        let connection = business_connection_from_updates(&updates).unwrap();
        assert_eq!(connection["is_enabled"], true);
        assert!(connection["rights"].is_null());
        assert_eq!(connection["user"]["id"], 42);
    }

    #[test]
    fn business_messages_carry_their_connection_and_reply() {
        let message = tl::enums::Message::Message(bare_message(7, 42, "hi", false));
        let reply = tl::enums::Message::Message(bare_message(6, 42, "hello", true));
        let update = tl::types::UpdateBotNewBusinessMessage {
            connection_id: "abc".into(),
            message,
            reply_to_message: Some(reply),
            qts: 1,
        };
        let value = business_message_json(&update, &[user(42)], &[]);
        assert_eq!(value["type"], "business_message");
        assert_eq!(value["message"]["id"], 7);
        assert_eq!(value["message"]["business_connection_id"], "abc");
        assert_eq!(value["reply_to_message"]["id"], 6);
        assert_eq!(value["reply_to_message"]["business_connection_id"], "abc");
    }

    #[test]
    fn edited_business_messages_may_come_without_a_reply() {
        let update = tl::types::UpdateBotEditBusinessMessage {
            connection_id: "abc".into(),
            message: tl::enums::Message::Message(bare_message(7, 42, "hi!", false)),
            reply_to_message: None,
            qts: 1,
        };
        let value = edited_business_message_json(&update, &[], &[]);
        assert_eq!(value["type"], "edited_business_message");
        assert_eq!(value["message"]["text"], "hi!");
        assert!(value["reply_to_message"].is_null());
    }

    fn updates(update: tl::enums::Update) -> tl::enums::Updates {
        tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![update],
            users: vec![user(42)],
            chats: Vec::new(),
            date: 0,
            seq: 0,
        })
    }

    /// A send or edit through a business connection is echoed as a business
    /// update, which the reply readers take the message from.
    #[test]
    fn replies_through_a_business_connection_are_read() {
        let sent = updates(tl::enums::Update::BotNewBusinessMessage(
            tl::types::UpdateBotNewBusinessMessage {
                connection_id: "abc".into(),
                message: tl::enums::Message::Message(bare_message(9, 42, "sent", true)),
                reply_to_message: None,
                qts: 1,
            },
        ));
        let value = sent_message_json(&sent, 42, "sent", None, 5, None);
        assert_eq!(
            (value["id"].clone(), value["text"].clone()),
            (json!(9), json!("sent"))
        );
        assert_eq!(new_messages_json(&sent).len(), 1);
        assert_eq!(first_new_message_json(&sent).unwrap()["id"], 9);

        let edited = updates(tl::enums::Update::BotEditBusinessMessage(
            tl::types::UpdateBotEditBusinessMessage {
                connection_id: "abc".into(),
                message: tl::enums::Message::Message(bare_message(9, 42, "edited", true)),
                reply_to_message: None,
                qts: 2,
            },
        ));
        let value = edited_message_json(&edited, 42, 9, "fallback");
        assert_eq!(value["text"], "edited");
    }

    #[test]
    fn deleted_business_messages_name_the_chat() {
        let update = tl::types::UpdateBotDeleteBusinessMessage {
            connection_id: "abc".into(),
            peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            messages: vec![3, 4],
            qts: 1,
        };
        let value = deleted_business_messages_json(&update, &[user(42)], &[]);
        assert_eq!(value["type"], "deleted_business_messages");
        let deleted = &value["deleted_business_messages"];
        assert_eq!(deleted["business_connection_id"], "abc");
        assert_eq!(deleted["chat"]["id"], 42);
        assert_eq!(deleted["chat"]["type"], "private");
        assert_eq!(deleted["message_ids"], json!([3, 4]));
    }
    #[test]
    fn business_callback_queries_carry_their_message_and_connection() {
        let update = tl::types::UpdateBusinessBotCallbackQuery {
            query_id: 99,
            user_id: 42,
            connection_id: "abc".into(),
            message: tl::enums::Message::Message(bare_message(7, 42, "pick", true)),
            reply_to_message: Some(tl::enums::Message::Message(bare_message(
                6, 42, "menu?", false,
            ))),
            chat_instance: 5,
            data: Some(vec![0xff, 0x01]),
        };
        let value = business_callback_query_json(&update, &[user(42)], &[]);
        assert_eq!(value["type"], "business_callback_query");
        let query = &value["callback_query"];
        assert_eq!(query["id"], "99");
        assert_eq!(query["from_user"]["first_name"], "Alice");
        assert_eq!(query["business_connection_id"], "abc");
        assert_eq!(query["message_id"], 7);
        assert_eq!(query["chat_instance"], "5");
        assert!(query["data"].is_null());
        assert_eq!(query["data_b64"], "_wE");
        assert_eq!(value["message"]["business_connection_id"], "abc");
        assert_eq!(value["reply_to_message"]["id"], 6);

        let text = tl::types::UpdateBusinessBotCallbackQuery {
            data: Some(b"ok".to_vec()),
            reply_to_message: None,
            ..update
        };
        let value = business_callback_query_json(&text, &[], &[]);
        assert_eq!(value["callback_query"]["data"], "ok");
        assert_eq!(value["callback_query"]["from_user"]["id"], 42);
        assert!(value["reply_to_message"].is_null());
    }
}
