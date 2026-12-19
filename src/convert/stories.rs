//! Stories as schema `story` JSON, from a `StoryItem` and the peer that
//! posted it, and the story pages and updates that carry them.

use grammers_tl_types as tl;
use serde_json::{json, Value};

use super::reactions::reaction_json;
use super::{
    entities_value, media_object_fields, raw_peer_chat_json, raw_sender_json, user_or_stub,
    versioned,
};

/// A story as schema `story`. `peer` posted it; a deleted story keeps only
/// its id and chat, and one the reply skipped (a close-friends story seen
/// from a list) its dates as well.
pub(crate) fn story_json(
    item: &tl::enums::StoryItem,
    peer: &tl::enums::Peer,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let chat = raw_peer_chat_json(peer, users, chats);
    let s = match item {
        tl::enums::StoryItem::Deleted(s) => {
            return versioned(json!({"id": s.id, "chat": chat, "is_deleted": true}));
        }
        tl::enums::StoryItem::Skipped(s) => {
            return versioned(json!({
                "id": s.id,
                "chat": chat,
                "date": s.date,
                "expire_date": s.expire_date,
                "is_close_friends": s.close_friends,
                "is_skipped": true,
            }));
        }
        tl::enums::StoryItem::Item(s) => s,
    };
    let (from_user, sender_chat) = raw_sender_json(s.from_id.as_ref(), users, chats);
    let (mut forward_from, mut forward_from_chat) = (Value::Null, Value::Null);
    let (mut forward_sender_name, mut forward_from_story_id) = (Value::Null, Value::Null);
    if let Some(tl::enums::StoryFwdHeader::Header(fwd)) = &s.fwd_from {
        (forward_from, forward_from_chat) = raw_sender_json(fwd.from.as_ref(), users, chats);
        forward_sender_name = json!(fwd.from_name);
        forward_from_story_id = json!(fwd.story_id);
    }
    let views = s
        .views
        .as_ref()
        .map_or(Value::Null, |tl::enums::StoryViews::Views(v)| {
            let reactions: Vec<Value> = v
                .reactions
                .iter()
                .flatten()
                .filter_map(|tl::enums::ReactionCount::Count(count)| {
                    let mut reaction = reaction_json(&count.reaction)?;
                    reaction["count"] = json!(count.count);
                    Some(reaction)
                })
                .collect();
            json!({
                "views_count": v.views_count,
                "forwards_count": v.forwards_count,
                "reactions_count": v.reactions_count,
                "reactions": reactions,
                "recent_viewers": v
                    .recent_viewers
                    .iter()
                    .flatten()
                    .map(|&id| user_or_stub(users, id))
                    .collect::<Vec<_>>(),
            })
        });
    let mut value = json!({
        "id": s.id,
        "chat": chat,
        "from_user": from_user,
        "sender_chat": sender_chat,
        "date": s.date,
        "expire_date": s.expire_date,
        "caption": s.caption.as_deref().filter(|caption| !caption.is_empty()),
        "entities": entities_value(s.entities.as_deref()),
        "is_pinned": s.pinned,
        "is_public": s.public,
        "is_close_friends": s.close_friends,
        "is_contacts": s.contacts,
        "is_selected_contacts": s.selected_contacts,
        "is_edited": s.edited,
        "is_outgoing": s.out,
        "has_protected_content": s.noforwards,
        "views": views,
        "sent_reaction": s.sent_reaction.as_ref().and_then(reaction_json),
        "forward_from": forward_from,
        "forward_from_chat": forward_from_chat,
        "forward_sender_name": forward_sender_name,
        "forward_from_story_id": forward_from_story_id,
    });
    let Value::Object(map) = &mut value else {
        unreachable!("built as an object")
    };
    map.extend(media_object_fields(Some(&s.media), users, chats));
    versioned(value)
}

/// A `stories.Stories` page of `peer`'s stories as `{"count", "stories"}`.
pub(crate) fn stories_page_json(
    page: &tl::enums::stories::Stories,
    peer: &tl::enums::Peer,
) -> Value {
    let tl::enums::stories::Stories::Stories(page) = page;
    let stories: Vec<Value> = page
        .stories
        .iter()
        .map(|item| story_json(item, peer, &page.users, &page.chats))
        .collect();
    json!({"count": page.count, "stories": stories})
}

/// The stories a peer has up, as `{"max_read_id", "stories"}`.
pub(crate) fn peer_stories_json(reply: &tl::enums::stories::PeerStories) -> Value {
    let tl::enums::stories::PeerStories::Stories(reply) = reply;
    let tl::enums::PeerStories::Stories(peer_stories) = &reply.stories;
    let stories: Vec<Value> = peer_stories
        .stories
        .iter()
        .map(|item| story_json(item, &peer_stories.peer, &reply.users, &reply.chats))
        .collect();
    json!({"max_read_id": peer_stories.max_read_id, "stories": stories})
}

/// The story an `Updates` reply (to `stories.sendStory`/`editStory`)
/// carries, as schema `story`.
pub(crate) fn updates_story_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = super::updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::Story(update) => {
            Some(story_json(&update.story, &update.peer, users, chats))
        }
        _ => None,
    })
}

/// A posted, edited or deleted story as envelope `story`.
pub(crate) fn story_update_json(
    update: &tl::types::UpdateStory,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": "story",
        "story": story_json(&update.story, &update.peer, users, chats),
    }))
}

/// A `messageMediaStory` (a story shared in a chat) as schema `story`: the
/// full story when Telegram sent it along, else its id and chat.
pub(crate) fn story_media_json(
    media: &tl::types::MessageMediaStory,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match &media.story {
        Some(item) => story_json(item, &media.peer, users, chats),
        None => versioned(json!({
            "id": media.id,
            "chat": raw_peer_chat_json(&media.peer, users, chats),
        })),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn user_peer() -> tl::enums::Peer {
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })
    }

    fn item(id: i32) -> tl::enums::StoryItem {
        tl::enums::StoryItem::Item(Box::new(tl::types::StoryItem {
            pinned: true,
            public: true,
            close_friends: false,
            min: false,
            noforwards: false,
            edited: false,
            contacts: false,
            selected_contacts: false,
            out: true,
            id,
            date: 100,
            from_id: None,
            fwd_from: None,
            expire_date: 86500,
            caption: Some("hello".into()),
            entities: Some(vec![tl::enums::MessageEntity::Bold(
                tl::types::MessageEntityBold {
                    offset: 0,
                    length: 5,
                },
            )]),
            media: tl::enums::MessageMedia::Photo(tl::types::MessageMediaPhoto {
                spoiler: false,
                live_photo: false,
                photo: None,
                ttl_seconds: None,
                video: None,
            }),
            media_areas: None,
            privacy: None,
            views: Some(tl::enums::StoryViews::Views(tl::types::StoryViews {
                has_viewers: true,
                views_count: 9,
                forwards_count: Some(1),
                reactions: None,
                reactions_count: Some(2),
                recent_viewers: Some(vec![42]),
            })),
            sent_reaction: None,
            albums: None,
            music: None,
        }))
    }

    #[test]
    fn stories_carry_their_chat_caption_and_views() {
        let users = [crate::convert::tests::raw_user(None)];
        let value = story_json(&item(3), &user_peer(), &users, &[]);
        assert_eq!(value["id"], 3);
        assert_eq!(value["chat"]["id"], 42);
        assert_eq!(value["caption"], "hello");
        assert_eq!(value["entities"][0]["type"], "bold");
        assert_eq!(value["media"], "photo");
        assert_eq!(value["is_pinned"], true);
        assert_eq!(value["is_outgoing"], true);
        assert_eq!(value["views"]["views_count"], 9);
        assert_eq!(value["views"]["recent_viewers"][0]["id"], 42);
    }

    #[test]
    fn deleted_and_skipped_stories_keep_their_id() {
        let deleted = tl::enums::StoryItem::Deleted(tl::types::StoryItemDeleted { id: 4 });
        let value = story_json(&deleted, &user_peer(), &[], &[]);
        assert_eq!(value["is_deleted"], true);
        assert_eq!(value["chat"]["id"], 42);
        let skipped = tl::enums::StoryItem::Skipped(tl::types::StoryItemSkipped {
            close_friends: true,
            live: false,
            id: 5,
            date: 1,
            expire_date: 2,
        });
        let value = story_json(&skipped, &user_peer(), &[], &[]);
        assert_eq!(
            (value["is_skipped"].clone(), value["expire_date"].clone()),
            (json!(true), json!(2))
        );
    }

    /// A story shared in a chat is the message's `story` media; without
    /// the story itself, only its id and chat.
    #[test]
    fn messages_share_stories_as_media() {
        let mut message = crate::convert::bare_message(8, 42, "", false);
        message.media = Some(tl::enums::MessageMedia::Story(Box::new(
            tl::types::MessageMediaStory {
                via_mention: false,
                peer: user_peer(),
                id: 3,
                story: Some(item(3)),
            },
        )));
        let value =
            super::super::raw_message_json(&tl::enums::Message::Message(message.clone()), &[], &[]);
        assert_eq!(value["media"], "story");
        assert_eq!(value["story"]["caption"], "hello");

        message.media = Some(tl::enums::MessageMedia::Story(Box::new(
            tl::types::MessageMediaStory {
                via_mention: false,
                peer: user_peer(),
                id: 3,
                story: None,
            },
        )));
        let value = super::super::raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
        assert_eq!(
            value["story"],
            versioned(json!({"id": 3, "chat": value["story"]["chat"].clone()}))
        );
    }

    #[test]
    fn story_updates_become_envelopes() {
        let update = tl::types::UpdateStory {
            peer: user_peer(),
            story: item(6),
        };
        let value = story_update_json(&update, &[], &[]);
        assert_eq!(value["type"], "story");
        assert_eq!(value["story"]["id"], 6);

        let updates = tl::enums::Updates::Updates(tl::types::Updates {
            updates: vec![tl::enums::Update::Story(update)],
            users: vec![],
            chats: vec![],
            date: 0,
            seq: 0,
        });
        assert_eq!(updates_story_json(&updates).unwrap()["id"], 6);
    }
}
