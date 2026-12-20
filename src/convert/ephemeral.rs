//! Ephemeral messages (past Pyrogram 2.0.106): messages in a chat that
//! only their receiver and the bot see, as schema `message` (with
//! `ephemeral_message_id` and `receiver_user`, and no `id`), and the
//! updates that bring them.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// An ephemeral message as schema `message`: the fields an ordinary
/// message has, its ephemeral id in `ephemeral_message_id` (its `id` is
/// `null`: it has none in the chat) and the user who sees it in
/// `receiver_user`. A message without a chat is in the private chat with
/// its receiver.
pub(crate) fn ephemeral_message_json(
    message: &tl::enums::EphemeralMessage,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::EphemeralMessage::Message(m) = message;
    let peer_id = m
        .peer_id
        .clone()
        .unwrap_or(tl::enums::Peer::User(tl::types::PeerUser {
            user_id: m.receiver_id,
        }));
    // A reply to another ephemeral message names it by its ephemeral id,
    // which no ordinary message has.
    let reply_to = m.reply_to.clone().filter(
        |reply| !matches!(reply, tl::enums::MessageReplyHeader::Header(h) if h.reply_to_ephemeral),
    );
    let raw = tl::types::Message {
        out: m.out,
        noforwards: m.noforwards,
        invert_media: m.invert_media,
        from_id: Some(m.from_id.clone()),
        reply_to,
        date: m.date,
        media: m.media.clone(),
        reply_markup: m.reply_markup.clone(),
        entities: m.entities.clone(),
        rich_message: m.rich_message.clone(),
        ..bare_message(m.id, 0, &m.message, m.out)
    };
    let raw = tl::types::Message { peer_id, ..raw };
    let mut value = raw_message_json(&tl::enums::Message::Message(raw), users, chats);
    value["id"] = Value::Null;
    value["ephemeral_message_id"] = json!(m.id);
    value["receiver_user"] = user_or_stub(users, m.receiver_id);
    if let Some(top) = m.top_msg_id {
        value["message_thread_id"] = json!(top);
    }
    value
}

/// The users, chats and updates of an `Updates` reply.
fn updates_parts(
    updates: &tl::enums::Updates,
) -> (&[tl::enums::Update], &[tl::enums::User], &[tl::enums::Chat]) {
    match updates {
        tl::enums::Updates::Updates(u) => (&u.updates, &u.users, &u.chats),
        tl::enums::Updates::Combined(u) => (&u.updates, &u.users, &u.chats),
        tl::enums::Updates::UpdateShort(u) => (std::slice::from_ref(&u.update), &[], &[]),
        _ => (&[], &[], &[]),
    }
}

/// The ephemeral message an `ephemeral.sendMessage` reply carries, as
/// schema `message`; `None` when it carries none.
pub(crate) fn sent_ephemeral_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    list.iter().find_map(|update| match update {
        tl::enums::Update::NewEphemeralMessage(u) => {
            Some(ephemeral_message_json(&u.message, users, chats))
        }
        _ => None,
    })
}

/// A new or edited ephemeral message as envelope `ephemeral_message` /
/// `edited_ephemeral_message`.
pub(crate) fn ephemeral_message_update_json(
    kind: &str,
    message: &tl::enums::EphemeralMessage,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": kind,
        "message": ephemeral_message_json(message, users, chats),
    }))
}

/// A press of a callback button on an ephemeral message, as envelope
/// `ephemeral_callback_query`: the query (`callback_query`) and the
/// message it came from.
pub(crate) fn ephemeral_callback_query_json(
    update: &tl::types::UpdateEphemeralBotCallbackQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let message = ephemeral_message_json(&update.message, users, chats);
    let mut query = json!({
        "id": update.query_id.to_string(),
        "from_user": user_or_stub(users, update.user_id),
        "chat": message["chat"].clone(),
        "chat_instance": update.chat_instance.map(|instance| instance.to_string()),
        "message_id": null,
        "inline_message_id": null,
        "game_short_name": null,
        "data": null,
    });
    // Non-UTF-8 data travels as base64 (`data_b64`), as in `callback_query`.
    match std::str::from_utf8(&update.data) {
        Ok(text) => query["data"] = json!(text),
        Err(_) => {
            query["data_b64"] = json!(crate::file_id::b64_urlsafe_encode(&update.data));
        }
    }
    versioned(json!({
        "type": "ephemeral_callback_query",
        "callback_query": versioned(query),
        "message": message,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ephemeral(id: i32, peer: Option<i64>, text: &str) -> tl::enums::EphemeralMessage {
        tl::enums::EphemeralMessage::Message(tl::types::EphemeralMessage {
            out: true,
            welcome_template: false,
            invert_media: false,
            noforwards: false,
            id,
            from_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }),
            peer_id: peer.map(peer_from_marked),
            receiver_id: 42,
            top_msg_id: None,
            date: 1_750_000_000,
            message: text.into(),
            entities: None,
            media: None,
            reply_markup: None,
            reply_to: None,
            rich_message: None,
            chat_instance: None,
            anchor_msg_id: None,
        })
    }

    #[test]
    fn ephemeral_messages_have_an_ephemeral_id_and_a_receiver() {
        let mut bot = crate::convert::tests::raw_user(None);
        if let tl::enums::User::User(u) = &mut bot {
            u.id = 7;
        }
        let value =
            ephemeral_message_json(&ephemeral(3, Some(-1000000000005), "psst"), &[bot], &[]);
        assert!(value["id"].is_null());
        assert_eq!(value["ephemeral_message_id"], 3);
        assert_eq!(value["receiver_user"]["id"], 42);
        assert_eq!(value["chat"]["id"], -1000000000005_i64);
        assert_eq!(value["from_user"]["id"], 7);
        assert_eq!(value["text"], "psst");
        assert_eq!(value["outgoing"], true);

        // without a chat, the message is in the private chat with its receiver
        let value = ephemeral_message_json(&ephemeral(4, None, "hi"), &[], &[]);
        assert_eq!(value["chat"]["id"], 42);
    }

    #[test]
    fn sends_and_updates_carry_the_ephemeral_message() {
        let update = tl::enums::Update::NewEphemeralMessage(tl::types::UpdateNewEphemeralMessage {
            message: ephemeral(3, Some(-1000000000005), "psst"),
        });
        let updates = tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![update],
            users: Vec::new(),
            chats: Vec::new(),
            date: 0,
            seq: 0,
        });
        let sent = sent_ephemeral_message_json(&updates).unwrap();
        assert_eq!(sent["ephemeral_message_id"], 3);
        assert!(sent_ephemeral_message_json(&tl::enums::Updates::TooLong).is_none());

        let envelope = ephemeral_message_update_json(
            "edited_ephemeral_message",
            &ephemeral(3, None, "edited"),
            &[],
            &[],
        );
        assert_eq!(envelope["type"], "edited_ephemeral_message");
        assert_eq!(envelope["message"]["text"], "edited");
    }

    #[test]
    fn callback_queries_on_ephemeral_messages_carry_the_message() {
        let update = tl::types::UpdateEphemeralBotCallbackQuery {
            query_id: 99,
            user_id: 42,
            peer: None,
            msg_id: 3,
            data: b"more".to_vec(),
            chat_instance: Some(5),
            message: ephemeral(3, Some(-1000000000005), "pick"),
        };
        let value = ephemeral_callback_query_json(&update, &[], &[]);
        assert_eq!(value["type"], "ephemeral_callback_query");
        let query = &value["callback_query"];
        assert_eq!(
            (query["id"].clone(), query["data"].clone()),
            (json!("99"), json!("more"))
        );
        assert_eq!(query["chat"]["id"], -1000000000005_i64);
        assert_eq!(query["chat_instance"], "5");
        assert_eq!(value["message"]["ephemeral_message_id"], 3);
    }
}
