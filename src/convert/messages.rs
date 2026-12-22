//! Raw messages as schema JSON, and the messages that `Updates` replies to
//! sends and edits carry.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// The message, user and chat lists of a `messages.Messages` reply.
pub(crate) fn messages_envelope_parts(
    res: &tl::enums::messages::Messages,
) -> (
    &[tl::enums::Message],
    &[tl::enums::User],
    &[tl::enums::Chat],
) {
    match res {
        tl::enums::messages::Messages::Messages(m) => (&m.messages, &m.users, &m.chats),
        tl::enums::messages::Messages::Slice(m) => (&m.messages, &m.users, &m.chats),
        tl::enums::messages::Messages::ChannelMessages(m) => (&m.messages, &m.users, &m.chats),
        // Only answers hashed requests; treated as no messages.
        tl::enums::messages::Messages::NotModified(_) => (&[], &[], &[]),
    }
}

/// A `messages.Messages` reply as `{"count", "messages"}`: the total the
/// server reports (the page's length when it reports none) and the page as
/// schema `message` objects.
pub(crate) fn messages_page_json(res: &tl::enums::messages::Messages) -> Value {
    let count = match res {
        tl::enums::messages::Messages::Slice(m) => m.count as usize,
        tl::enums::messages::Messages::ChannelMessages(m) => m.count as usize,
        tl::enums::messages::Messages::NotModified(m) => m.count as usize,
        tl::enums::messages::Messages::Messages(m) => m.messages.len(),
    };
    let (messages, users, chats) = messages_envelope_parts(res);
    let messages: Vec<Value> = messages
        .iter()
        .map(|message| raw_message_json(message, users, chats))
        .collect();
    json!({"count": count, "messages": messages})
}

/// A message's chat and sender when the caller already has them, so they are
/// not looked up (and built) from the user/chat lists; `None` looks one up.
#[derive(Default)]
pub(crate) struct KnownPeers {
    pub(crate) chat: Option<Value>,
    /// `(from_user, sender_chat)`
    pub(crate) sender: Option<(Value, Value)>,
}

/// A raw TL message as schema `message`, its peers looked up in the reply's
/// user/chat lists.
pub(crate) fn raw_message_json(
    message: &tl::enums::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    raw_message_json_with(message, users, chats, KnownPeers::default())
}

/// `raw_message_json`, with the chat and sender in `known` used as they are.
pub(crate) fn raw_message_json_with(
    message: &tl::enums::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
    known: KnownPeers,
) -> Value {
    let (mut map, raw_text, media, entities, markup) = match message {
        tl::enums::Message::Message(m) => {
            let mut map = common_message_fields(
                m.id,
                m.date,
                m.out,
                m.post,
                m.from_id.as_ref(),
                &m.peer_id,
                m.reply_to.as_ref(),
                users,
                chats,
                known,
            );
            map.extend(message_extra_fields(m, users, chats));
            (
                map,
                m.message.as_str(),
                m.media.as_ref(),
                m.entities.as_deref(),
                m.reply_markup.as_ref(),
            )
        }
        tl::enums::Message::Service(m) => {
            let mut map = common_message_fields(
                m.id,
                m.date,
                m.out,
                m.post,
                m.from_id.as_ref(),
                &m.peer_id,
                m.reply_to.as_ref(),
                users,
                chats,
                known,
            );
            map.insert("mentioned".into(), json!(m.mentioned));
            // set even for kinds with no `service`: Pyrogram 2.0.106 gave no
            // service message a reply id, so shim clients drop it
            map.insert("service_message".into(), json!(true));
            map.insert(
                "direct_messages_topic".into(),
                suggested_posts::direct_messages_topic_json(
                    &m.peer_id,
                    m.saved_peer_id.as_ref(),
                    users,
                    chats,
                ),
            );
            map.extend(service_action_fields(m, users, chats));
            (map, "", None, None, None)
        }
        // A deleted message: Pyrogram's `Message.empty`.
        tl::enums::Message::Empty(m) => {
            let (from_user, sender_chat) = known.sender.unwrap_or_default();
            let value = json!({
                "id": m.id,
                "empty": true,
                "date": Value::Null,
                "outgoing": false,
                "chat": known.chat,
                "from_user": from_user,
                "sender_chat": sender_chat,
                "reply_to_message_id": Value::Null,
            });
            let Value::Object(map) = value else {
                unreachable!("built as an object")
            };
            (map, "", None, None, None)
        }
    };

    let media_fields = media_object_fields(media, users, chats);
    // Service messages carry neither text nor caption.
    let (text, caption) = if matches!(message, tl::enums::Message::Service(_)) {
        (None, None)
    } else {
        text_and_caption(&media_fields["media"], raw_text)
    };
    map.entry("service").or_insert(Value::Null);
    map.insert("text".into(), json!(text));
    map.insert("caption".into(), json!(caption));
    map.insert("entities".into(), entities_value(entities));
    map.insert("reply_markup".into(), reply_markup_json(markup));
    map.extend(media_fields);
    versioned(Value::Object(map))
}

/// A regular message's forward, via-bot, grouping, edit, view and signature
/// fields.
pub(crate) fn message_extra_fields(
    m: &tl::types::Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> serde_json::Map<String, Value> {
    let mut map = serde_json::Map::new();
    let mut set = |key: &str, value: Value| {
        map.insert(key.into(), value);
    };
    set("mentioned", json!(m.mentioned));
    set("from_scheduled", json!(m.from_scheduled));
    set("has_protected_content", json!(m.noforwards));
    set(
        "media_group_id",
        json!(m.grouped_id.map(|id| id.to_string())),
    );
    set("author_signature", json!(m.post_author));
    set("edit_date", json!(m.edit_date));
    set("views", json!(m.views));
    set("forwards", json!(m.forwards));
    set("effect_id", json!(m.effect));
    set("sender_boost_count", json!(m.from_boosts_applied));
    set("sender_tag", json!(m.from_rank));
    set("is_from_offline", json!(m.offline));
    set("paid_star_count", json!(m.paid_message_stars));
    set(
        "fact_check",
        m.factcheck.as_ref().map_or(Value::Null, fact_check_json),
    );
    set(
        "rich_message",
        m.rich_message.as_ref().map_or(Value::Null, |rich| {
            rich_messages::rich_message_json(rich, users)
        }),
    );
    set(
        "suggested_post_info",
        m.suggested_post
            .as_ref()
            .map_or(Value::Null, suggested_posts::suggested_post_info_json),
    );
    set(
        "direct_messages_topic",
        suggested_posts::direct_messages_topic_json(
            &m.peer_id,
            m.saved_peer_id.as_ref(),
            users,
            chats,
        ),
    );
    set(
        "is_paid_post",
        json!(m.paid_suggested_post_stars || m.paid_suggested_post_ton),
    );
    set(
        "sender_business_bot",
        m.via_business_bot_id
            .map_or(Value::Null, |id| user_or_stub(users, id)),
    );
    // A guest bot's reply names whose message summoned it.
    let (caller_user, caller_chat) = match &m.guestchat_via_from {
        Some(tl::enums::Peer::User(p)) => (user_or_stub(users, p.user_id), Value::Null),
        Some(peer) => (Value::Null, raw_peer_chat_json(peer, users, chats)),
        None => (Value::Null, Value::Null),
    };
    set("guest_bot_caller_user", caller_user);
    set("guest_bot_caller_chat", caller_chat);
    // On a link preview the flag places the preview, not a caption.
    set(
        "show_caption_above_media",
        json!(m.invert_media && !matches!(m.media, Some(tl::enums::MessageMedia::WebPage(_)))),
    );
    set(
        "link_preview_options",
        match &m.media {
            Some(tl::enums::MessageMedia::WebPage(w)) => {
                link_preview_options_json(w, m.invert_media)
            }
            _ => Value::Null,
        },
    );
    set(
        "reactions",
        m.reactions
            .as_ref()
            .map_or(Value::Null, reactions::message_reactions_json),
    );
    set(
        "reply_to_top_message_id",
        json!(match &m.reply_to {
            Some(tl::enums::MessageReplyHeader::Header(h)) => h.reply_to_top_id,
            _ => None,
        }),
    );
    set(
        "via_bot",
        m.via_bot_id
            .map_or(Value::Null, |id| user_or_stub(users, id)),
    );

    let (mut from, mut from_chat, mut sender_name) = (Value::Null, Value::Null, Value::Null);
    let (mut date, mut message_id, mut signature) = (Value::Null, Value::Null, Value::Null);
    if let Some(tl::enums::MessageFwdHeader::Header(fwd)) = &m.fwd_from {
        date = json!(fwd.date);
        sender_name = json!(fwd.from_name);
        match &fwd.from_id {
            Some(tl::enums::Peer::User(p)) => from = user_or_stub(users, p.user_id),
            Some(peer) => {
                from_chat = raw_peer_chat_json(peer, users, chats);
                message_id = json!(fwd.channel_post);
                signature = json!(fwd.post_author);
            }
            None => {}
        }
    }
    set(
        "forward_origin",
        m.fwd_from.as_ref().map_or(Value::Null, |fwd| {
            origin::message_origin_json(fwd, users, chats)
        }),
    );
    set("forward_from", from);
    set("forward_sender_name", sender_name);
    set("forward_from_chat", from_chat);
    set("forward_from_message_id", message_id);
    set("forward_signature", signature);
    set("forward_date", date);
    map
}

/// A service message's `service` kind and the field it fills; actions
/// Pyrogram has no kind for leave `service` null.
pub(crate) fn service_action_fields(
    m: &tl::types::MessageService,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> serde_json::Map<String, Value> {
    use tl::enums::MessageAction as A;
    let sender_id = match &m.from_id {
        Some(tl::enums::Peer::User(p)) => Some(p.user_id),
        _ => None,
    };
    let (kind, key, value) = match &m.action {
        A::ChatAddUser(a) => (
            "new_chat_members",
            "new_chat_members",
            json!(
                a.users
                    .iter()
                    .map(|&id| user_or_stub(users, id))
                    .collect::<Vec<_>>()
            ),
        ),
        A::ChatJoinedByLink(_) | A::ChatJoinedByRequest => (
            "new_chat_members",
            "new_chat_members",
            json!(sender_id.map(|id| vec![user_or_stub(users, id)])),
        ),
        A::ChatDeleteUser(a) => (
            "left_chat_members",
            "left_chat_member",
            user_or_stub(users, a.user_id),
        ),
        A::ChatEditTitle(a) => ("new_chat_title", "new_chat_title", json!(a.title)),
        A::ChatEditPhoto(a) => (
            "new_chat_photo",
            "new_chat_photo",
            match &a.photo {
                tl::enums::Photo::Photo(photo) => {
                    photo_json_from_photo(photo, None).unwrap_or(Value::Null)
                }
                tl::enums::Photo::Empty(_) => Value::Null,
            },
        ),
        A::ChatDeletePhoto => ("delete_chat_photo", "delete_chat_photo", json!(true)),
        A::ChatCreate(_) => ("group_chat_created", "group_chat_created", json!(true)),
        A::ChannelCreate(_) => ("channel_chat_created", "channel_chat_created", json!(true)),
        A::ChatMigrateTo(a) => (
            "migrate_to_chat_id",
            "migrate_to_chat_id",
            json!(marked_channel_id(a.channel_id)),
        ),
        A::ChannelMigrateFrom(a) => (
            "migrate_from_chat_id",
            "migrate_from_chat_id",
            json!(marked_chat_id(a.chat_id)),
        ),
        // The pinned message is the one the service message replies to.
        A::PinMessage => (
            "pinned_message",
            "pinned_message_id",
            json!(match &m.reply_to {
                Some(tl::enums::MessageReplyHeader::Header(h)) => h.reply_to_msg_id,
                _ => None,
            }),
        ),
        A::GameScore(a) => ("game_high_score", "game_high_score", json!(a.score)),
        A::GroupCall(a) => match a.duration {
            Some(duration) => (
                "video_chat_ended",
                "video_chat_ended",
                json!({"duration": duration}),
            ),
            None => ("video_chat_started", "video_chat_started", json!({})),
        },
        A::GroupCallScheduled(a) => (
            "video_chat_scheduled",
            "video_chat_scheduled",
            json!({"start_date": a.schedule_date}),
        ),
        A::InviteToGroupCall(a) => (
            "video_chat_members_invited",
            "video_chat_members_invited",
            json!({"users": a.users.iter().map(|&id| user_or_stub(users, id)).collect::<Vec<_>>()}),
        ),
        A::WebViewDataSentMe(a) => (
            "web_app_data",
            "web_app_data",
            json!({"data": a.data, "button_text": a.text}),
        ),
        A::RequestedPeerSentMe(a) => {
            let (kind, value) =
                shared_peers::shared_peers_fields(a.button_id, Some(&a.peers), None);
            (kind, kind, value)
        }
        A::RequestedPeer(a) => {
            let (kind, value) =
                shared_peers::shared_peers_fields(a.button_id, None, Some(&a.peers));
            (kind, kind, value)
        }
        action => {
            let mut map = serde_json::Map::new();
            // Kinds past Pyrogram 2.0.106, each family in its own module.
            let found = forum::topic_action_fields(action)
                .or_else(|| giveaways::action_fields(action))
                .or_else(|| payments::action_fields(action))
                .or_else(|| gifts::action_fields(m, users, chats))
                .or_else(|| checklists::action_fields(action, users, chats))
                .or_else(|| polls::action_fields(action))
                .or_else(|| chat_events::action_fields(m, users, chats))
                .or_else(|| suggested_posts::action_fields(action))
                .or_else(|| bot_services::action_fields(action, users, chats))
                .or_else(|| passport::action_fields(action));
            if let Some((kind, value)) = found {
                map.insert("service".into(), json!(kind));
                map.insert(kind.into(), value);
                // A topic's first message opens its thread.
                if kind == "forum_topic_created" {
                    map.insert("message_thread_id".into(), json!(m.id));
                    map.insert("is_topic_message".into(), json!(true));
                }
            }
            return map;
        }
    };
    let mut map = serde_json::Map::new();
    map.insert("service".into(), json!(kind));
    map.insert(key.into(), value);
    if matches!(m.action, A::ChatJoinedByRequest) {
        // Pyrogram 2.0.106 had no kind for it: shim clients drop it
        map.insert("joined_by_request".into(), json!(true));
    }
    map
}

/// The fields every non-empty message shares: identity, time, direction,
/// chat, sender and reply target.
#[allow(clippy::too_many_arguments)]
pub(crate) fn common_message_fields(
    id: i32,
    date: i32,
    outgoing: bool,
    post: bool,
    from_id: Option<&tl::enums::Peer>,
    peer_id: &tl::enums::Peer,
    reply_to: Option<&tl::enums::MessageReplyHeader>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
    known: KnownPeers,
) -> serde_json::Map<String, Value> {
    let (from_user, sender_chat) = known
        .sender
        .unwrap_or_else(|| raw_message_sender_json(from_id, peer_id, outgoing, post, users, chats));
    let chat = known
        .chat
        .unwrap_or_else(|| raw_peer_chat_json(peer_id, users, chats));
    let (reply_to_message_id, message_thread_id, is_topic_message) = match reply_to {
        // In a forum topic, a message that replies to no other one replies
        // to the topic's first message, which is the thread id.
        Some(tl::enums::MessageReplyHeader::Header(h)) => (
            h.reply_to_msg_id,
            h.reply_to_top_id.or(if h.forum_topic {
                h.reply_to_msg_id
            } else {
                None
            }),
            h.forum_topic.then_some(true),
        ),
        _ => (None, None, None),
    };
    let (reply_to_checklist_task_id, reply_to_poll_option_id) = match reply_to {
        Some(tl::enums::MessageReplyHeader::Header(h)) => (
            h.todo_item_id,
            h.poll_option.as_deref().map(polls::option_persistent_id),
        ),
        _ => (None, None),
    };
    // the part of the replied-to message a reply quotes
    // (a quote of a rich message also keeps its rich texts)
    let quote = match reply_to {
        Some(tl::enums::MessageReplyHeader::Header(h))
            if h.quote_text.is_some() || h.quote_rich.is_some() =>
        {
            let mut quote = json!({
                "text": h.quote_text.as_deref().unwrap_or_default(),
                "entities": entities_value(h.quote_entities.as_deref()),
                "position": h.quote_offset,
                "is_manual": h.quote,
            });
            if let Some(texts) = &h.quote_rich {
                quote["rich_texts"] = rich_messages::rich_texts_json(texts, users);
            }
            quote
        }
        _ => Value::Null,
    };
    let (external_reply, reply_to_story) = match reply_to {
        Some(tl::enums::MessageReplyHeader::Header(h)) => {
            (origin::external_reply_json(h, users, chats), Value::Null)
        }
        Some(tl::enums::MessageReplyHeader::MessageReplyStoryHeader(h)) => (
            Value::Null,
            versioned(json!({
                "id": h.story_id,
                "chat": raw_peer_chat_json(&h.peer, users, chats),
            })),
        ),
        None => (Value::Null, Value::Null),
    };
    let value = json!({
        "id": id,
        "date": (date != 0).then_some(date),
        "outgoing": outgoing,
        "chat": chat,
        "from_user": from_user,
        "sender_chat": sender_chat,
        "reply_to_message_id": reply_to_message_id,
        "message_thread_id": message_thread_id,
        "is_topic_message": is_topic_message,
        "quote": quote,
        "external_reply": external_reply,
        "reply_to_story": reply_to_story,
        "reply_to_checklist_task_id": reply_to_checklist_task_id,
        "reply_to_poll_option_id": reply_to_poll_option_id,
    });
    let Value::Object(map) = value else {
        unreachable!("built as an object")
    };
    map
}

/// A message with only id, chat, text and direction set, for send/edit
/// replies that do not echo a full message.
pub(crate) fn bare_message(id: i32, chat_id: i64, text: &str, out: bool) -> tl::types::Message {
    tl::types::Message {
        out,
        mentioned: false,
        media_unread: false,
        silent: false,
        post: false,
        from_scheduled: false,
        legacy: false,
        edit_hide: false,
        pinned: false,
        noforwards: false,
        invert_media: false,
        offline: false,
        video_processing_pending: false,
        paid_suggested_post_stars: false,
        paid_suggested_post_ton: false,
        id,
        from_id: None,
        from_boosts_applied: None,
        from_rank: None,
        peer_id: peer_from_marked(chat_id),
        saved_peer_id: None,
        fwd_from: None,
        via_bot_id: None,
        via_business_bot_id: None,
        guestchat_via_from: None,
        reply_to: None,
        date: 0,
        message: text.to_string(),
        media: None,
        reply_markup: None,
        entities: None,
        views: None,
        forwards: None,
        replies: None,
        edit_date: None,
        post_author: None,
        grouped_id: None,
        reactions: None,
        restriction_reason: None,
        ttl_period: None,
        quick_reply_shortcut_id: None,
        effect: None,
        factcheck: None,
        report_delivery_until_date: None,
        paid_message_stars: None,
        suggested_post: None,
        schedule_repeat_period: None,
        summary_from_language: None,
        rich_message: None,
    }
}

/// The raw `Peer` a marked (Bot API) chat id stands for: users positive,
/// basic groups negative, channels below -10^12.
pub(crate) fn peer_from_marked(chat_id: i64) -> tl::enums::Peer {
    const CHANNEL_OFFSET: i64 = 1_000_000_000_000;
    if chat_id >= 0 {
        tl::enums::Peer::User(tl::types::PeerUser { user_id: chat_id })
    } else if chat_id <= -CHANNEL_OFFSET {
        tl::enums::Peer::Channel(tl::types::PeerChannel {
            channel_id: -chat_id - CHANNEL_OFFSET,
        })
    } else {
        tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: -chat_id })
    }
}

/// A raw `Peer`'s marked (Bot API) id.
pub(crate) fn raw_peer_marked_id(peer: &tl::enums::Peer) -> i64 {
    match peer {
        tl::enums::Peer::User(p) => marked_user_id(p.user_id),
        tl::enums::Peer::Chat(p) => marked_chat_id(p.chat_id),
        tl::enums::Peer::Channel(p) => marked_channel_id(p.channel_id),
    }
}

/// A raw message's peer; `None` for `messageEmpty`.
pub(crate) fn message_peer_id(message: &tl::enums::Message) -> Option<&tl::enums::Peer> {
    match message {
        tl::enums::Message::Message(m) => Some(&m.peer_id),
        tl::enums::Message::Service(m) => Some(&m.peer_id),
        tl::enums::Message::Empty(_) => None,
    }
}

/// A raw TL dialog as schema `dialog`, its chat and top message looked up in
/// the reply's lists (`top_message` is null when not found).
pub(crate) fn dialog_json(
    dialog: &tl::types::Dialog,
    messages: &[tl::enums::Message],
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let chat_id = raw_peer_marked_id(&dialog.peer);
    let top_message = messages
        .iter()
        .find(|message| {
            message_peer_id(message).is_some_and(|peer| raw_peer_marked_id(peer) == chat_id)
        })
        .map(|message| raw_message_json(message, users, chats))
        .unwrap_or(Value::Null);
    versioned(json!({
        "chat": raw_peer_chat_json(&dialog.peer, users, chats),
        "top_message": top_message,
        "unread_messages_count": dialog.unread_count,
        "unread_mentions_count": dialog.unread_mentions_count,
        "unread_mark": dialog.unread_mark,
        "is_pinned": dialog.pinned,
    }))
}

/// The edited message echoed by a `messages.editMessage` reply. Should the
/// reply not include it (not seen in practice), a message is built from the
/// call arguments so the method still returns one.
pub(crate) fn edited_message_json(
    updates: &tl::enums::Updates,
    chat_id: i64,
    message_id: i32,
    text: &str,
) -> Value {
    let (updates, users, chats): (
        Option<&[tl::enums::Update]>,
        &[tl::enums::User],
        &[tl::enums::Chat],
    ) = match updates {
        tl::enums::Updates::Updates(u) => (Some(&u.updates), &u.users, &u.chats),
        tl::enums::Updates::Combined(u) => (Some(&u.updates), &u.users, &u.chats),
        _ => (None, &[], &[]),
    };

    if let Some(edited) = updates.and_then(|updates| {
        updates.iter().find_map(|update| match update {
            tl::enums::Update::EditMessage(u) => Some(&u.message),
            tl::enums::Update::EditChannelMessage(u) => Some(&u.message),
            // edited through a business connection
            tl::enums::Update::BotEditBusinessMessage(u) => Some(&u.message),
            _ => None,
        })
    }) {
        return raw_message_json(edited, users, chats);
    }

    // Fallback: not echoed.
    let message = bare_message(message_id, chat_id, text, true);
    raw_message_json(&tl::enums::Message::Message(message), &[], &[])
}

/// The update, user and chat lists of an `Updates` reply (none for the
/// short forms).
pub(crate) fn updates_parts(
    updates: &tl::enums::Updates,
) -> (
    Option<&[tl::enums::Update]>,
    &[tl::enums::User],
    &[tl::enums::Chat],
) {
    match updates {
        tl::enums::Updates::Updates(u) => (Some(&u.updates), &u.users, &u.chats),
        tl::enums::Updates::Combined(u) => (Some(&u.updates), &u.users, &u.chats),
        _ => (None, &[], &[]),
    }
}

/// The message of a new-message update, one sent through a business
/// connection included (the reply readers' view of an `Updates` reply).
pub(crate) fn new_message(update: &tl::enums::Update) -> Option<&tl::enums::Message> {
    match update {
        tl::enums::Update::NewMessage(u) => Some(&u.message),
        tl::enums::Update::NewChannelMessage(u) => Some(&u.message),
        tl::enums::Update::NewScheduledMessage(u) => Some(&u.message),
        tl::enums::Update::BotNewBusinessMessage(u) => Some(&u.message),
        _ => None,
    }
}

/// The first new message of an `Updates` reply as schema `message`, such as
/// the service message a pin produces.
pub(crate) fn first_new_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    let message = list?.iter().find_map(new_message)?;
    Some(raw_message_json(message, users, chats))
}

/// The poll an `Updates` reply carries, as schema `poll`: a poll-results
/// update (votes), or an edited message's poll (a stopped poll). `None` when
/// neither is there.
pub(crate) fn updates_poll_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::MessagePoll(update) => update.poll.as_ref().map(|poll| {
            poll_media_json(
                &tl::types::MessageMediaPoll {
                    poll: poll.clone(),
                    results: update.results.clone(),
                    attached_media: None,
                },
                users,
                chats,
            )
        }),
        tl::enums::Update::EditMessage(tl::types::UpdateEditMessage { message, .. })
        | tl::enums::Update::EditChannelMessage(tl::types::UpdateEditChannelMessage {
            message,
            ..
        }) => match message {
            tl::enums::Message::Message(tl::types::Message {
                media: Some(tl::enums::MessageMedia::Poll(poll)),
                ..
            }) => Some(poll_media_json(poll, users, chats)),
            _ => None,
        },
        _ => None,
    })
}

/// The edited message an `Updates` reply echoes, as schema `message`.
pub(crate) fn updates_edited_message_json(updates: &tl::enums::Updates) -> Option<Value> {
    let (list, users, chats) = updates_parts(updates);
    list?.iter().find_map(|update| match update {
        tl::enums::Update::EditMessage(u) => Some(raw_message_json(&u.message, users, chats)),
        tl::enums::Update::EditChannelMessage(u) => {
            Some(raw_message_json(&u.message, users, chats))
        }
        _ => None,
    })
}

/// Every new message of an `Updates` reply, in order, as schema `message`
/// (forwards, albums).
pub(crate) fn new_messages_json(updates: &tl::enums::Updates) -> Vec<Value> {
    let (list, users, chats) = updates_parts(updates);
    list.unwrap_or_default()
        .iter()
        .filter_map(new_message)
        .map(|message| raw_message_json(message, users, chats))
        .collect()
}

/// The sent message echoed by a `messages.sendMessage`/`sendMedia` reply;
/// with several echoed, the one `updateMessageId` binds to `random_id`.
/// Should the reply not include it (not seen in practice), a message is
/// built from the call arguments; `media_kind` is the sent media's kind
/// (`None` for text).
pub(crate) fn sent_message_json(
    updates: &tl::enums::Updates,
    chat_id: i64,
    text: &str,
    reply_to_message_id: Option<i32>,
    random_id: i64,
    media_kind: Option<&str>,
) -> Value {
    if let tl::enums::Updates::UpdateShortSentMessage(short) = updates {
        return short_sent_message_json(short, chat_id, text, reply_to_message_id);
    }

    let (list, users, chats) = updates_parts(updates);

    if let Some(list) = list {
        let candidates: Vec<&tl::enums::Message> = list.iter().filter_map(new_message).collect();
        let message = match candidates.len() {
            1 => candidates.first().copied(),
            0 => None,
            _ => list
                .iter()
                .find_map(|update| match update {
                    tl::enums::Update::MessageId(u) if u.random_id == random_id => Some(u.id),
                    _ => None,
                })
                .and_then(|id| candidates.iter().copied().find(|m| m.id() == id)),
        };
        if let Some(message) = message {
            return raw_message_json(message, users, chats);
        }
    }

    // Fallback: not echoed. `updateMessageId` may still give the id.
    let message_id = list
        .and_then(|list| {
            list.iter().find_map(|update| match update {
                tl::enums::Update::MessageId(u) if u.random_id == random_id => Some(u.id),
                _ => None,
            })
        })
        .unwrap_or(0);

    let message = bare_message(message_id, chat_id, text, true);
    let mut value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    value["reply_to_message_id"] = json!(reply_to_message_id);
    if let Some(kind) = media_kind {
        let (text, caption) = text_and_caption(&json!(kind), text);
        value["media"] = json!(kind);
        value["text"] = json!(text);
        value["caption"] = json!(caption);
    }
    value
}

/// The `updateShortSentMessage` echo of a private-chat send as schema
/// `message`. It carries no peers: `chat` is left null for the caller to
/// fill, and the sender stays unset.
pub(crate) fn short_sent_message_json(
    short: &tl::types::UpdateShortSentMessage,
    chat_id: i64,
    text: &str,
    reply_to_message_id: Option<i32>,
) -> Value {
    let mut message = bare_message(short.id, chat_id, text, short.out);
    message.date = short.date;
    message.media = short.media.clone();
    message.entities = short.entities.clone();
    let mut value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    value["reply_to_message_id"] = json!(reply_to_message_id);
    value["chat"] = Value::Null;
    value
}
