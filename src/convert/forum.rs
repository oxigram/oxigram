//! Forum topics as schema JSON (`forum_topic`, a `messages.ForumTopics`
//! page) and the topic service actions.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::{raw_message_json, raw_sender_json, versioned};

/// The message id of a forum's General topic, which always exists.
const GENERAL_TOPIC_ID: i32 = 1;

/// A topic as schema `forum_topic`, its creator and top message looked up
/// in the reply's lists. A deleted topic keeps only its id.
pub(crate) fn forum_topic_json(
    topic: &tl::enums::ForumTopic,
    messages: &[tl::enums::Message],
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let t = match topic {
        tl::enums::ForumTopic::Topic(t) => t,
        tl::enums::ForumTopic::Deleted(t) => {
            return versioned(json!({"message_thread_id": t.id, "is_deleted": true}));
        }
    };
    let (creator, creator_chat) = raw_sender_json(Some(&t.from_id), users, chats);
    let top_message = messages
        .iter()
        .find(|message| message_id(message) == Some(t.top_message))
        .map_or(Value::Null, |message| {
            raw_message_json(message, users, chats)
        });
    versioned(json!({
        "message_thread_id": t.id,
        "name": t.title,
        "icon_color": t.icon_color,
        "icon_custom_emoji_id": t.icon_emoji_id,
        "date": t.date,
        "creator": creator,
        "creator_chat": creator_chat,
        "is_general": t.id == GENERAL_TOPIC_ID,
        "is_closed": t.closed,
        "is_pinned": t.pinned,
        "is_hidden": t.hidden,
        "is_my": t.my,
        "top_message_id": t.top_message,
        "top_message": top_message,
        "unread_count": t.unread_count,
        "unread_mentions_count": t.unread_mentions_count,
        "unread_reactions_count": t.unread_reactions_count,
    }))
}

/// A `messages.ForumTopics` reply as `{"count", "topics"}`.
pub(crate) fn forum_topics_page_json(page: &tl::enums::messages::ForumTopics) -> Value {
    let tl::enums::messages::ForumTopics::Topics(page) = page;
    let topics: Vec<Value> = page
        .topics
        .iter()
        .map(|topic| forum_topic_json(topic, &page.messages, &page.users, &page.chats))
        .collect();
    json!({"count": page.count, "topics": topics})
}

fn message_id(message: &tl::enums::Message) -> Option<i32> {
    match message {
        tl::enums::Message::Message(m) => Some(m.id),
        tl::enums::Message::Service(m) => Some(m.id),
        tl::enums::Message::Empty(_) => None,
    }
}

/// The `(service kind, field, value)` a topic action fills: a created
/// topic, or an edit, which is a close, reopen, hide, unhide or rename.
pub(crate) fn topic_action_fields(
    action: &tl::enums::MessageAction,
) -> Option<(&'static str, Value)> {
    match action {
        tl::enums::MessageAction::TopicCreate(a) => Some((
            "forum_topic_created",
            json!({
                "name": a.title,
                "icon_color": a.icon_color,
                "icon_custom_emoji_id": a.icon_emoji_id,
            }),
        )),
        tl::enums::MessageAction::TopicEdit(a) => Some(match (a.closed, a.hidden) {
            (Some(true), _) => ("forum_topic_closed", json!({})),
            (Some(false), _) => ("forum_topic_reopened", json!({})),
            (None, Some(true)) => ("general_forum_topic_hidden", json!({})),
            (None, Some(false)) => ("general_forum_topic_unhidden", json!({})),
            (None, None) => (
                "forum_topic_edited",
                json!({"name": a.title, "icon_custom_emoji_id": a.icon_emoji_id}),
            ),
        }),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn channel_peer() -> tl::enums::Peer {
        tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 })
    }

    fn service(id: i32, action: tl::enums::MessageAction) -> tl::enums::Message {
        tl::enums::Message::Service(tl::types::MessageService {
            out: false,
            mentioned: false,
            media_unread: false,
            reactions_are_possible: false,
            silent: false,
            post: false,
            legacy: false,
            id,
            from_id: None,
            peer_id: channel_peer(),
            saved_peer_id: None,
            reply_to: None,
            date: 60,
            action,
            reactions: None,
            ttl_period: None,
        })
    }

    fn topic_edit(closed: Option<bool>, hidden: Option<bool>) -> tl::enums::MessageAction {
        tl::enums::MessageAction::TopicEdit(tl::types::MessageActionTopicEdit {
            title: Some("Renamed".into()),
            icon_emoji_id: None,
            closed,
            hidden,
        })
    }

    fn topic(id: i32, closed: bool) -> tl::enums::ForumTopic {
        tl::enums::ForumTopic::Topic(tl::types::ForumTopic {
            my: true,
            closed,
            pinned: false,
            short: false,
            hidden: false,
            title_missing: false,
            id,
            date: 50,
            peer: channel_peer(),
            title: "Ideas".into(),
            icon_color: 0x6FB9F0,
            icon_emoji_id: Some(5),
            top_message: 9,
            read_inbox_max_id: 0,
            read_outbox_max_id: 0,
            unread_count: 3,
            unread_mentions_count: 0,
            unread_reactions_count: 0,
            unread_poll_votes_count: 0,
            from_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            notify_settings: tl::enums::PeerNotifySettings::Settings(
                tl::types::PeerNotifySettings {
                    show_previews: None,
                    silent: None,
                    mute_until: None,
                    ios_sound: None,
                    android_sound: None,
                    other_sound: None,
                    stories_muted: None,
                    stories_hide_sender: None,
                    stories_ios_sound: None,
                    stories_android_sound: None,
                    stories_other_sound: None,
                },
            ),
            draft: None,
        })
    }

    /// A created topic opens its own thread; every edit names one kind.
    #[test]
    fn topic_actions_become_service_messages() {
        let created = raw_message_json(
            &service(
                10,
                tl::enums::MessageAction::TopicCreate(tl::types::MessageActionTopicCreate {
                    title_missing: false,
                    title: "Ideas".into(),
                    icon_color: 1,
                    icon_emoji_id: None,
                }),
            ),
            &[],
            &[],
        );
        assert_eq!(created["service"], json!("forum_topic_created"));
        assert_eq!(created["forum_topic_created"]["name"], json!("Ideas"));
        assert_eq!(created["message_thread_id"], json!(10));
        assert_eq!(created["is_topic_message"], json!(true));

        for (closed, hidden, kind) in [
            (Some(true), None, "forum_topic_closed"),
            (Some(false), None, "forum_topic_reopened"),
            (None, Some(true), "general_forum_topic_hidden"),
            (None, Some(false), "general_forum_topic_unhidden"),
            (None, None, "forum_topic_edited"),
        ] {
            let value = raw_message_json(&service(11, topic_edit(closed, hidden)), &[], &[]);
            assert_eq!(value["service"], json!(kind));
            assert!(value[kind].is_object(), "{kind} carries its payload");
        }
        let edited = raw_message_json(&service(11, topic_edit(None, None)), &[], &[]);
        assert_eq!(edited["forum_topic_edited"]["name"], json!("Renamed"));
    }

    /// A topic message without a reply points at the topic; a reply in a
    /// topic keeps its target and names the topic as the thread.
    #[test]
    fn topic_messages_carry_their_thread() {
        let header = |msg_id: i32, top_id: Option<i32>| {
            tl::enums::MessageReplyHeader::Header(tl::types::MessageReplyHeader {
                reply_to_scheduled: false,
                forum_topic: true,
                quote: false,
                reply_to_ephemeral: false,
                reply_to_msg_id: Some(msg_id),
                reply_to_peer_id: None,
                reply_from: None,
                reply_media: None,
                reply_to_top_id: top_id,
                quote_text: None,
                quote_entities: None,
                quote_offset: None,
                todo_item_id: None,
                poll_option: None,
                quote_rich: None,
            })
        };
        let mut message = crate::convert::bare_message(20, -1000000000007, "hi", false);
        message.reply_to = Some(header(10, None));
        let value = raw_message_json(&tl::enums::Message::Message(message.clone()), &[], &[]);
        assert_eq!(value["message_thread_id"], json!(10));
        assert_eq!(value["is_topic_message"], json!(true));

        message.reply_to = Some(header(15, Some(10)));
        let value = raw_message_json(&tl::enums::Message::Message(message.clone()), &[], &[]);
        assert_eq!(value["reply_to_message_id"], json!(15));
        assert_eq!(value["message_thread_id"], json!(10));
        assert_eq!(value["quote"], Value::Null);

        // a quoting reply carries the quote
        let Some(tl::enums::MessageReplyHeader::Header(mut quoting)) = message.reply_to.take()
        else {
            unreachable!("set above")
        };
        quoting.quote = true;
        quoting.quote_text = Some("part".into());
        quoting.quote_offset = Some(3);
        message.reply_to = Some(tl::enums::MessageReplyHeader::Header(quoting));
        let value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
        assert_eq!(
            value["quote"],
            json!({"text": "part", "entities": null, "position": 3, "is_manual": true})
        );
    }

    #[test]
    fn forum_topics_pages_pair_topics_with_their_top_messages() {
        let top = crate::convert::bare_message(9, -1000000000007, "latest", false);
        let page = tl::enums::messages::ForumTopics::Topics(tl::types::messages::ForumTopics {
            top_icons: None,
            order_by_create_date: false,
            count: 3,
            topics: vec![
                topic(1, false),
                topic(4, true),
                tl::enums::ForumTopic::Deleted(tl::types::ForumTopicDeleted { id: 6 }),
            ],
            messages: vec![tl::enums::Message::Message(top)],
            chats: vec![],
            users: vec![],
            pts: 0,
        });
        let value = forum_topics_page_json(&page);
        assert_eq!(value["count"], json!(3));
        let general = &value["topics"][0];
        assert_eq!(general["message_thread_id"], json!(1));
        assert_eq!(general["is_general"], json!(true));
        assert_eq!(general["name"], json!("Ideas"));
        assert_eq!(general["icon_custom_emoji_id"], json!(5));
        assert_eq!(general["top_message"]["text"], json!("latest"));
        assert_eq!(value["topics"][1]["is_closed"], json!(true));
        assert_eq!(value["topics"][1]["is_general"], json!(false));
        assert_eq!(
            value["topics"][2],
            versioned(json!({"message_thread_id": 6, "is_deleted": true}))
        );
    }
}
