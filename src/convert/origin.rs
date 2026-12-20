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
}
