//! Where a message came from (past Pyrogram 2.0.106): the Bot API's
//! `MessageOrigin`, read from a forward header. Forwards carry it as
//! `forward_origin`, replies to messages in other chats as their
//! `external_reply`'s `origin`.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// A forward header as schema `message_origin`: `{"type", "date", ...}`,
/// where `type` is `user` (`sender_user`), `hidden_user`
/// (`sender_user_name`), `chat` (`sender_chat`, for anonymous group admins)
/// or `channel` (`chat` and `message_id`, for channel posts); the last two
/// also carry `author_signature`.
pub(crate) fn message_origin_json(
    header: &tl::enums::MessageFwdHeader,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::MessageFwdHeader::Header(fwd) = header;
    match &fwd.from_id {
        Some(tl::enums::Peer::User(p)) => json!({
            "type": "user",
            "date": fwd.date,
            "sender_user": user_or_stub(users, p.user_id),
        }),
        Some(peer @ tl::enums::Peer::Channel(_)) if fwd.channel_post.is_some() => json!({
            "type": "channel",
            "date": fwd.date,
            "chat": raw_peer_chat_json(peer, users, chats),
            "message_id": fwd.channel_post,
            "author_signature": fwd.post_author,
        }),
        Some(peer) => json!({
            "type": "chat",
            "date": fwd.date,
            "sender_chat": raw_peer_chat_json(peer, users, chats),
            "author_signature": fwd.post_author,
        }),
        None => json!({
            "type": "hidden_user",
            "date": fwd.date,
            "sender_user_name": fwd.from_name,
        }),
    }
}

/// What a reply header says of a replied-to message in another chat (or
/// one the reply can't reach): schema `external_reply`, its `origin`, `chat`
/// and `message_id` (with a chat) and its media as a message's media fields.
/// Null for replies within the chat.
pub(crate) fn external_reply_json(
    header: &tl::types::MessageReplyHeader,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    if header.reply_from.is_none()
        && header.reply_to_peer_id.is_none()
        && header.reply_media.is_none()
    {
        return Value::Null;
    }
    let mut map = media_object_fields(header.reply_media.as_ref(), users, chats);
    map.insert(
        "origin".into(),
        header
            .reply_from
            .as_ref()
            .map_or(Value::Null, |fwd| message_origin_json(fwd, users, chats)),
    );
    let chat = header.reply_to_peer_id.as_ref();
    map.insert(
        "chat".into(),
        chat.map_or(Value::Null, |peer| raw_peer_chat_json(peer, users, chats)),
    );
    map.insert("message_id".into(), json!(chat.and(header.reply_to_msg_id)));
    Value::Object(map)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn header(
        from_id: Option<tl::enums::Peer>,
        channel_post: Option<i32>,
    ) -> tl::enums::MessageFwdHeader {
        tl::enums::MessageFwdHeader::Header(tl::types::MessageFwdHeader {
            imported: false,
            saved_out: false,
            from_id,
            from_name: Some("Ann".into()),
            date: 50,
            channel_post,
            post_author: Some("ed".into()),
            saved_from_peer: None,
            saved_from_msg_id: None,
            saved_from_id: None,
            saved_from_name: None,
            saved_date: None,
            psa_type: None,
        })
    }

    #[test]
    fn origins_by_sender() {
        let user = tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 });
        let channel = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 9 });

        let value = message_origin_json(&header(Some(user), None), &[], &[]);
        assert_eq!(
            (value["type"].as_str(), &value["date"]),
            (Some("user"), &json!(50))
        );
        assert_eq!(value["sender_user"]["id"], 7);

        let value = message_origin_json(&header(None, None), &[], &[]);
        assert_eq!(value["type"], "hidden_user");
        assert_eq!(value["sender_user_name"], "Ann");

        let value = message_origin_json(&header(Some(channel.clone()), Some(11)), &[], &[]);
        assert_eq!(value["type"], "channel");
        assert_eq!(value["chat"]["id"], -1_000_000_000_009_i64);
        assert_eq!(
            (&value["message_id"], &value["author_signature"]),
            (&json!(11), &json!("ed"))
        );

        // an anonymous admin's message: the group, no post id
        let value = message_origin_json(&header(Some(channel), None), &[], &[]);
        assert_eq!(value["type"], "chat");
        assert_eq!(value["sender_chat"]["id"], -1_000_000_000_009_i64);
    }

    fn reply_header() -> tl::types::MessageReplyHeader {
        tl::types::MessageReplyHeader {
            reply_to_scheduled: false,
            forum_topic: false,
            quote: false,
            reply_to_ephemeral: false,
            reply_to_msg_id: Some(30),
            reply_to_peer_id: None,
            reply_from: None,
            reply_media: None,
            reply_to_top_id: None,
            quote_text: None,
            quote_entities: None,
            quote_offset: None,
            todo_item_id: None,
            poll_option: None,
            quote_rich: None,
        }
    }

    #[test]
    fn replies_within_the_chat_are_not_external() {
        assert!(external_reply_json(&reply_header(), &[], &[]).is_null());
    }

    #[test]
    fn external_replies_describe_the_other_chat_s_message() {
        let mut header = reply_header();
        header.reply_to_peer_id = Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
            channel_id: 9,
        }));
        header.reply_from = Some(super::tests::header(
            Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
                channel_id: 9,
            })),
            Some(30),
        ));
        header.reply_media = Some(tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
            value: 4,
            emoticon: "🎲".into(),
            game_outcome: None,
        }));
        let value = external_reply_json(&header, &[], &[]);
        assert_eq!(value["chat"]["id"], -1_000_000_000_009_i64);
        assert_eq!(value["message_id"], 30);
        assert_eq!(value["origin"]["type"], "channel");
        assert_eq!(value["media"], "dice");
        assert_eq!(value["dice"]["value"], 4);
    }

    #[test]
    fn story_replies_name_the_story() {
        let mut message = bare_message(4, 42, "nice", false);
        message.reply_to = Some(tl::enums::MessageReplyHeader::MessageReplyStoryHeader(
            tl::types::MessageReplyStoryHeader {
                peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }),
                story_id: 3,
            },
        ));
        let value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
        assert_eq!(value["reply_to_story"]["id"], 3);
        assert_eq!(value["reply_to_story"]["chat"]["id"], 7);
        assert!(value["external_reply"].is_null());
        assert!(value["reply_to_message_id"].is_null());
    }
}
