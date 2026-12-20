//! Stories as schema `story` JSON, from a `StoryItem` and the peer that
//! posted it, and the story pages and updates that carry them.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::reactions::reaction_json;
use super::{
    entities_value, media_object_fields, raw_message_json, raw_peer_chat_json, raw_sender_json,
    user_or_stub, versioned,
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
        .map_or(Value::Null, |views| story_views_json(views, users));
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
    value["areas"] = json!(
        s.media_areas
            .iter()
            .flatten()
            .filter_map(area_json)
            .collect::<Vec<_>>()
    );
    value["music"] = s
        .music
        .as_ref()
        .and_then(super::document_json)
        .unwrap_or(Value::Null);
    value["album_ids"] = json!(s.albums);
    let Value::Object(map) = &mut value else {
        unreachable!("built as an object")
    };
    map.extend(media_object_fields(Some(&s.media), users, chats));
    versioned(value)
}

/// Where an area sits on a story, in percent of the media's size.
pub(crate) fn position_json(coordinates: &tl::enums::MediaAreaCoordinates) -> Value {
    let tl::enums::MediaAreaCoordinates::Coordinates(c) = coordinates;
    json!({
        "x": c.x,
        "y": c.y,
        "width": c.w,
        "height": c.h,
        "rotation": c.rotation,
        "corner_radius": c.radius,
    })
}

fn geo_fields(geo: &tl::enums::GeoPoint) -> (Value, Value) {
    match geo {
        tl::enums::GeoPoint::Point(point) => (json!(point.lat), json!(point.long)),
        tl::enums::GeoPoint::Empty => (Value::Null, Value::Null),
    }
}

/// A clickable area on a story as schema `story_area`, tagged by `type`;
/// the input-only forms (venues by inline result, channels by input peer)
/// never come back from Telegram and give `None`.
fn area_json(area: &tl::enums::MediaArea) -> Option<Value> {
    use tl::enums::MediaArea as A;
    Some(match area {
        A::GeoPoint(a) => {
            let (latitude, longitude) = geo_fields(&a.geo);
            json!({
                "type": "location",
                "position": position_json(&a.coordinates),
                "latitude": latitude,
                "longitude": longitude,
                "address": a.address.as_ref().map(|tl::enums::GeoPointAddress::Address(address)| json!({
                    "country_code": address.country_iso2,
                    "state": address.state,
                    "city": address.city,
                    "street": address.street,
                })),
            })
        }
        A::Venue(a) => {
            let (latitude, longitude) = geo_fields(&a.geo);
            json!({
                "type": "venue",
                "position": position_json(&a.coordinates),
                "latitude": latitude,
                "longitude": longitude,
                "title": a.title,
                "address": a.address,
                "provider": a.provider,
                "venue_id": a.venue_id,
                "venue_type": a.venue_type,
            })
        }
        A::SuggestedReaction(a) => json!({
            "type": "suggested_reaction",
            "position": position_json(&a.coordinates),
            "reaction": reaction_json(&a.reaction),
            "is_dark": a.dark,
            "is_flipped": a.flipped,
        }),
        A::ChannelPost(a) => json!({
            "type": "channel_post",
            "position": position_json(&a.coordinates),
            "chat_id": super::marked_channel_id(a.channel_id),
            "message_id": a.msg_id,
        }),
        A::Url(a) => json!({
            "type": "link",
            "position": position_json(&a.coordinates),
            "url": a.url,
        }),
        A::Weather(a) => json!({
            "type": "weather",
            "position": position_json(&a.coordinates),
            "emoji": a.emoji,
            "temperature": a.temperature_c,
            "color": a.color,
        }),
        A::StarGift(a) => json!({
            "type": "unique_gift",
            "position": position_json(&a.coordinates),
            "slug": a.slug,
        }),
        A::InputMediaAreaVenue(_) | A::InputMediaAreaChannelPost(_) => return None,
    })
}

/// A story's view counts as schema `story_views`: views, forwards,
/// reactions (each with its count) and some recent viewers.
pub(crate) fn story_views_json(views: &tl::enums::StoryViews, users: &[tl::enums::User]) -> Value {
    let tl::enums::StoryViews::Views(v) = views;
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
}

/// A `stories.StoryViews` reply as a list of schema `story_views`.
pub(crate) fn stories_views_json(reply: &tl::enums::stories::StoryViews) -> Value {
    let tl::enums::stories::StoryViews::Views(reply) = reply;
    Value::from(
        reply
            .views
            .iter()
            .map(|views| story_views_json(views, &reply.users))
            .collect::<Vec<_>>(),
    )
}

/// One entry of a story's viewer or reactor list, as schema
/// `story_interaction`: a view or reaction (`user` or `chat`, `date`,
/// `reaction`), a message forwarding the story (`message`), or a story
/// reposting it (`story`).
fn interaction_json(blocked: bool, blocked_from_stories: bool, fields: Value) -> Value {
    let mut value = json!({
        "is_blocked": blocked,
        "is_blocked_from_stories": blocked_from_stories,
    });
    if let (Value::Object(map), Value::Object(extra)) = (&mut value, fields) {
        map.extend(extra);
    }
    versioned(value)
}

fn view_json(
    view: &tl::enums::StoryView,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match view {
        tl::enums::StoryView::View(v) => interaction_json(
            v.blocked,
            v.blocked_my_stories_from,
            json!({
                "type": "view",
                "user": user_or_stub(users, v.user_id),
                "date": v.date,
                "reaction": v.reaction.as_ref().and_then(reaction_json),
            }),
        ),
        tl::enums::StoryView::PublicForward(v) => interaction_json(
            v.blocked,
            v.blocked_my_stories_from,
            json!({"type": "forward", "message": raw_message_json(&v.message, users, chats)}),
        ),
        tl::enums::StoryView::PublicRepost(v) => interaction_json(
            v.blocked,
            v.blocked_my_stories_from,
            json!({"type": "repost", "story": story_json(&v.story, &v.peer_id, users, chats)}),
        ),
    }
}

fn reaction_entry_json(
    entry: &tl::enums::StoryReaction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match entry {
        tl::enums::StoryReaction::Reaction(r) => {
            let (user, chat) = raw_sender_json(Some(&r.peer_id), users, chats);
            interaction_json(
                false,
                false,
                json!({
                    "type": "reaction",
                    "user": user,
                    "chat": chat,
                    "date": r.date,
                    "reaction": reaction_json(&r.reaction),
                }),
            )
        }
        tl::enums::StoryReaction::PublicForward(r) => interaction_json(
            false,
            false,
            json!({"type": "forward", "message": raw_message_json(&r.message, users, chats)}),
        ),
        tl::enums::StoryReaction::PublicRepost(r) => interaction_json(
            false,
            false,
            json!({"type": "repost", "story": story_json(&r.story, &r.peer_id, users, chats)}),
        ),
    }
}

/// A `stories.StoryViewsList` page as `{"count", "views_count",
/// "forwards_count", "reactions_count", "interactions", "next_offset"}`.
pub(crate) fn story_views_page_json(page: &tl::enums::stories::StoryViewsList) -> Value {
    let tl::enums::stories::StoryViewsList::List(page) = page;
    json!({
        "count": page.count,
        "views_count": page.views_count,
        "forwards_count": page.forwards_count,
        "reactions_count": page.reactions_count,
        "interactions": page
            .views
            .iter()
            .map(|view| view_json(view, &page.users, &page.chats))
            .collect::<Vec<_>>(),
        "next_offset": page.next_offset,
    })
}

/// A `stories.StoryReactionsList` page as `{"count", "interactions",
/// "next_offset"}`.
pub(crate) fn story_reactions_page_json(page: &tl::enums::stories::StoryReactionsList) -> Value {
    let tl::enums::stories::StoryReactionsList::List(page) = page;
    json!({
        "count": page.count,
        "interactions": page
            .reactions
            .iter()
            .map(|entry| reaction_entry_json(entry, &page.users, &page.chats))
            .collect::<Vec<_>>(),
        "next_offset": page.next_offset,
    })
}

/// A report's next step as schema `report_result`: options to choose
/// from, a comment to add, or done.
pub(crate) fn report_result_json(result: &tl::enums::ReportResult) -> Value {
    match result {
        tl::enums::ReportResult::ChooseOption(r) => json!({
            "type": "choose_option",
            "title": r.title,
            "options": r
                .options
                .iter()
                .map(|tl::enums::MessageReportOption::Option(o)| {
                    json!({"text": o.text, "option": o.option})
                })
                .collect::<Vec<_>>(),
        }),
        tl::enums::ReportResult::AddComment(r) => json!({
            "type": "add_comment",
            "is_optional": r.optional,
            "option": r.option,
        }),
        tl::enums::ReportResult::Reported => json!({"type": "reported"}),
    }
}

/// A story album as schema `story_album`: its id, title and cover.
pub(crate) fn story_album_json(album: &tl::enums::StoryAlbum) -> Value {
    let tl::enums::StoryAlbum::Album(album) = album;
    json!({
        "album_id": album.album_id,
        "title": album.title,
        "icon_photo": match &album.icon_photo {
            Some(tl::enums::Photo::Photo(photo)) => super::photo_json_from_photo(photo, None),
            _ => None,
        },
        "icon_video": album.icon_video.as_ref().and_then(super::document_json),
    })
}

/// A `stories.Albums` reply as a list of schema `story_album`.
pub(crate) fn story_albums_json(reply: &tl::enums::stories::Albums) -> Value {
    match reply {
        tl::enums::stories::Albums::Albums(reply) => Value::from(
            reply
                .albums
                .iter()
                .map(story_album_json)
                .collect::<Vec<_>>(),
        ),
        tl::enums::stories::Albums::NotModified => json!([]),
    }
}

/// A `stories.Stories` page of `peer`'s stories as `{"count", "stories"}`.
pub(crate) fn stories_page_json(
    page: &tl::enums::stories::Stories,
    peer: &tl::enums::Peer,
) -> Value {
    let tl::enums::stories::Stories::Stories(page) = page;
    let pinned_to_top = page.pinned_to_top.as_deref().unwrap_or_default();
    let stories: Vec<Value> = page
        .stories
        .iter()
        .map(|item| {
            let mut story = story_json(item, peer, &page.users, &page.chats);
            let id = story["id"].as_i64().unwrap_or_default() as i32;
            story["is_pinned_to_top"] = json!(pinned_to_top.contains(&id));
            story
        })
        .collect();
    json!({"count": page.count, "stories": stories})
}

/// The account's stealth mode as schema `stealth_mode`: until when it is
/// on, and until when it cannot be turned on again.
pub(crate) fn stealth_mode_json(mode: &tl::enums::StoriesStealthMode) -> Value {
    let tl::enums::StoriesStealthMode::Mode(mode) = mode;
    json!({
        "active_until_date": mode.active_until_date,
        "cooldown_until_date": mode.cooldown_until_date,
    })
}

/// A peer's stories as schema `chat_stories` (`chat`, `max_read_id`,
/// `stories`).
fn chat_stories_json(
    peer_stories: &tl::enums::PeerStories,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::PeerStories::Stories(peer_stories) = peer_stories;
    json!({
        "chat": raw_peer_chat_json(&peer_stories.peer, users, chats),
        "max_read_id": peer_stories.max_read_id,
        "stories": peer_stories
            .stories
            .iter()
            .map(|item| story_json(item, &peer_stories.peer, users, chats))
            .collect::<Vec<_>>(),
    })
}

/// A `stories.AllStories` page as `{"state", "has_more", "count",
/// "chats", "stealth_mode"}` (`chats` of schema `chat_stories`; none when
/// nothing changed since `state`).
pub(crate) fn all_stories_json(reply: &tl::enums::stories::AllStories) -> Value {
    match reply {
        tl::enums::stories::AllStories::Stories(page) => json!({
            "state": page.state,
            "has_more": page.has_more,
            "count": page.count,
            "chats": page
                .peer_stories
                .iter()
                .map(|peer_stories| chat_stories_json(peer_stories, &page.users, &page.chats))
                .collect::<Vec<_>>(),
            "stealth_mode": stealth_mode_json(&page.stealth_mode),
        }),
        tl::enums::stories::AllStories::NotModified(page) => json!({
            "state": page.state,
            "has_more": false,
            "count": 0,
            "chats": [],
            "stealth_mode": stealth_mode_json(&page.stealth_mode),
        }),
    }
}

/// A `stories.FoundStories` page as `{"count", "stories", "next_offset"}`.
pub(crate) fn found_stories_json(page: &tl::enums::stories::FoundStories) -> Value {
    let tl::enums::stories::FoundStories::Stories(page) = page;
    json!({
        "count": page.count,
        "stories": page
            .stories
            .iter()
            .map(|tl::enums::FoundStory::Story(found)| {
                story_json(&found.story, &found.peer, &page.users, &page.chats)
            })
            .collect::<Vec<_>>(),
        "next_offset": page.next_offset,
    })
}

/// The stealth mode an `Updates` reply carries, as schema `stealth_mode`.
pub(crate) fn updates_stealth_mode_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, _, _) = super::updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::StoriesStealthMode(update) => {
            Some(stealth_mode_json(&update.stealth_mode))
        }
        _ => None,
    })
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

/// A chat's stories seen up to `max_id` (on another device too), as
/// envelope `stories_read`.
pub(crate) fn stories_read_json(
    update: &tl::types::UpdateReadStories,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": "stories_read",
        "stories_read": {
            "chat": raw_peer_chat_json(&update.peer, users, chats),
            "max_id": update.max_id,
        },
    }))
}

/// A reaction to a story as envelope `story_reaction`: the account's own
/// (on another device) to a story of `chat`, or someone's (`user` or
/// `actor_chat`) to one of the account's stories (`chat` null).
pub(crate) fn story_reaction_update_json(
    update: &tl::enums::Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<Value> {
    let (chat, actor, story_id, reaction, outgoing) = match update {
        tl::enums::Update::SentStoryReaction(u) => (
            raw_peer_chat_json(&u.peer, users, chats),
            None,
            u.story_id,
            &u.reaction,
            true,
        ),
        tl::enums::Update::NewStoryReaction(u) => {
            (Value::Null, Some(&u.peer), u.story_id, &u.reaction, false)
        }
        _ => return None,
    };
    let (user, actor_chat) = raw_sender_json(actor, users, chats);
    Some(versioned(json!({
        "type": "story_reaction",
        "story_reaction": {
            "chat": chat,
            "story_id": story_id,
            "user": user,
            "actor_chat": actor_chat,
            "reaction": reaction_json(reaction),
            "is_outgoing": outgoing,
        },
    })))
}

/// The account's stealth mode changing, as envelope `stealth_mode`.
pub(crate) fn stealth_mode_update_json(update: &tl::types::UpdateStoriesStealthMode) -> Value {
    versioned(json!({
        "type": "stealth_mode",
        "stealth_mode": stealth_mode_json(&update.stealth_mode),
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

    #[test]
    fn viewer_pages_cover_views_forwards_and_reposts() {
        let users = [crate::convert::tests::raw_user(None)];
        let page = tl::enums::stories::StoryViewsList::List(tl::types::stories::StoryViewsList {
            count: 2,
            views_count: 5,
            forwards_count: 1,
            reactions_count: 1,
            views: vec![
                tl::enums::StoryView::View(tl::types::StoryView {
                    blocked: false,
                    blocked_my_stories_from: true,
                    user_id: 42,
                    date: 7,
                    reaction: Some(tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                        emoticon: "🔥".into(),
                    })),
                }),
                tl::enums::StoryView::PublicRepost(tl::types::StoryViewPublicRepost {
                    blocked: false,
                    blocked_my_stories_from: false,
                    peer_id: user_peer(),
                    story: item(8),
                }),
            ],
            chats: vec![],
            users: users.to_vec(),
            next_offset: Some("next".into()),
        });
        let value = story_views_page_json(&page);
        assert_eq!(value["views_count"], 5);
        assert_eq!(value["next_offset"], "next");
        let view = &value["interactions"][0];
        assert_eq!(view["type"], "view");
        assert_eq!(view["user"]["id"], 42);
        assert_eq!(view["reaction"], json!({"emoji": "🔥"}));
        assert_eq!(view["is_blocked_from_stories"], true);
        assert_eq!(value["interactions"][1]["type"], "repost");
        assert_eq!(value["interactions"][1]["story"]["id"], 8);
    }

    #[test]
    fn report_results_name_their_step() {
        let choose = tl::enums::ReportResult::ChooseOption(tl::types::ReportResultChooseOption {
            title: "Why?".into(),
            options: vec![tl::enums::MessageReportOption::Option(
                tl::types::MessageReportOption {
                    text: "Spam".into(),
                    option: vec![1, 2],
                },
            )],
        });
        assert_eq!(
            report_result_json(&choose),
            json!({"type": "choose_option", "title": "Why?",
                   "options": [{"text": "Spam", "option": [1, 2]}]})
        );
        assert_eq!(
            report_result_json(&tl::enums::ReportResult::Reported),
            json!({"type": "reported"})
        );
    }

    #[test]
    fn story_pages_mark_stories_pinned_to_top() {
        let page = tl::enums::stories::Stories::Stories(tl::types::stories::Stories {
            count: 2,
            stories: vec![item(3), item(4)],
            pinned_to_top: Some(vec![4]),
            chats: vec![],
            users: vec![],
        });
        let value = stories_page_json(&page, &user_peer());
        assert_eq!(value["stories"][0]["is_pinned_to_top"], false);
        assert_eq!(value["stories"][1]["is_pinned_to_top"], true);
    }

    #[test]
    fn all_stories_pages_group_stories_by_chat() {
        let mode = tl::enums::StoriesStealthMode::Mode(tl::types::StoriesStealthMode {
            active_until_date: Some(9),
            cooldown_until_date: None,
        });
        let page = tl::enums::stories::AllStories::Stories(tl::types::stories::AllStories {
            has_more: true,
            count: 1,
            state: "s1".into(),
            peer_stories: vec![tl::enums::PeerStories::Stories(tl::types::PeerStories {
                peer: user_peer(),
                max_read_id: Some(2),
                stories: vec![item(3)],
            })],
            chats: vec![],
            users: vec![],
            stealth_mode: mode.clone(),
        });
        let value = all_stories_json(&page);
        assert_eq!(
            (value["state"].clone(), value["has_more"].clone()),
            (json!("s1"), json!(true))
        );
        assert_eq!(value["chats"][0]["chat"]["id"], 42);
        assert_eq!(value["chats"][0]["max_read_id"], 2);
        assert_eq!(value["chats"][0]["stories"][0]["id"], 3);
        assert_eq!(value["stealth_mode"]["active_until_date"], 9);

        let unchanged = tl::enums::stories::AllStories::NotModified(
            tl::types::stories::AllStoriesNotModified {
                state: "s2".into(),
                stealth_mode: mode,
            },
        );
        assert_eq!(all_stories_json(&unchanged)["chats"], json!([]));
    }

    #[test]
    fn stories_list_their_areas() {
        let coordinates =
            tl::enums::MediaAreaCoordinates::Coordinates(tl::types::MediaAreaCoordinates {
                x: 50.0,
                y: 40.0,
                w: 20.0,
                h: 10.0,
                rotation: 15.0,
                radius: None,
            });
        let tl::enums::StoryItem::Item(mut story) = item(3) else {
            unreachable!("item builds a story")
        };
        story.media_areas = Some(vec![
            tl::enums::MediaArea::Url(tl::types::MediaAreaUrl {
                coordinates: coordinates.clone(),
                url: "https://example.org".into(),
            }),
            tl::enums::MediaArea::ChannelPost(tl::types::MediaAreaChannelPost {
                coordinates: coordinates.clone(),
                channel_id: 7,
                msg_id: 9,
            }),
            tl::enums::MediaArea::SuggestedReaction(tl::types::MediaAreaSuggestedReaction {
                dark: true,
                flipped: false,
                coordinates,
                reaction: tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                    emoticon: "❤".into(),
                }),
            }),
        ]);
        story.albums = Some(vec![2]);
        let value = story_json(&tl::enums::StoryItem::Item(story), &user_peer(), &[], &[]);
        let areas = &value["areas"];
        assert_eq!(areas[0]["type"], "link");
        assert_eq!(areas[0]["position"]["width"], 20.0);
        assert_eq!(areas[0]["position"]["rotation"], 15.0);
        assert_eq!(areas[1]["chat_id"], -1000000000007i64);
        assert_eq!(areas[1]["message_id"], 9);
        assert_eq!(areas[2]["reaction"], json!({"emoji": "❤"}));
        assert_eq!(areas[2]["is_dark"], true);
        assert_eq!(value["album_ids"], json!([2]));
        assert_eq!(value["music"], Value::Null);
    }

    #[test]
    fn albums_name_their_cover() {
        let album = tl::enums::StoryAlbum::Album(tl::types::StoryAlbum {
            album_id: 2,
            title: "Trips".into(),
            icon_photo: None,
            icon_video: None,
        });
        assert_eq!(
            story_album_json(&album),
            json!({"album_id": 2, "title": "Trips", "icon_photo": null, "icon_video": null})
        );
        let reply = tl::enums::stories::Albums::Albums(tl::types::stories::Albums {
            hash: 0,
            albums: vec![album],
        });
        assert_eq!(story_albums_json(&reply)[0]["album_id"], 2);
        assert_eq!(
            story_albums_json(&tl::enums::stories::Albums::NotModified),
            json!([])
        );
    }

    #[test]
    fn story_reads_reactions_and_stealth_become_envelopes() {
        let users = [crate::convert::tests::raw_user(None)];
        let read = stories_read_json(
            &tl::types::UpdateReadStories {
                peer: user_peer(),
                max_id: 4,
            },
            &users,
            &[],
        );
        assert_eq!(read["type"], "stories_read");
        assert_eq!(read["stories_read"]["max_id"], 4);

        let fire = tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
            emoticon: "🔥".into(),
        });
        let sent = story_reaction_update_json(
            &tl::enums::Update::SentStoryReaction(tl::types::UpdateSentStoryReaction {
                peer: user_peer(),
                story_id: 3,
                reaction: fire.clone(),
            }),
            &users,
            &[],
        )
        .unwrap();
        let sent = &sent["story_reaction"];
        assert_eq!(
            (sent["is_outgoing"].clone(), sent["chat"]["id"].clone()),
            (json!(true), json!(42))
        );
        assert!(sent["user"].is_null());

        let received = story_reaction_update_json(
            &tl::enums::Update::NewStoryReaction(tl::types::UpdateNewStoryReaction {
                story_id: 3,
                peer: user_peer(),
                reaction: fire,
            }),
            &users,
            &[],
        )
        .unwrap();
        let received = &received["story_reaction"];
        assert_eq!(received["user"]["id"], 42);
        assert!(received["chat"].is_null());
        assert_eq!(received["reaction"], json!({"emoji": "🔥"}));

        let stealth = stealth_mode_update_json(&tl::types::UpdateStoriesStealthMode {
            stealth_mode: tl::enums::StoriesStealthMode::Mode(tl::types::StoriesStealthMode {
                active_until_date: Some(5),
                cooldown_until_date: Some(9),
            }),
        });
        assert_eq!(stealth["stealth_mode"]["cooldown_until_date"], 9);
    }
}
