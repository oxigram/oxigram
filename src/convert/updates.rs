//! Updates as schema envelopes (`update_json` routes each kind), and the
//! update kinds Pyrogram has handlers for beyond messages and queries:
//! deleted messages, user statuses, polls, chosen inline results, chat
//! member changes, join requests and (past Pyrogram) message reactions, as
//! schema envelopes. Each takes the users and chats the update arrived with.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::reactions::reaction_json;
use super::{
    channel_member_json, chat_member_json, find_user, invite_link_json, location_media_json,
    marked_channel_id, pack_inline_message_id, poll_media_json, raw_peer_chat_json,
    raw_sender_json, raw_user_json, user_or_stub, versioned,
};
use crate::file_id::b64_urlsafe_encode;

use grammers_client::message::Message;
use grammers_client::peer::Peer;
use grammers_client::update::Update;

use super::*;

/// A grammers `Message` as schema `message`, with chat and sender from
/// grammers' peer map. Its own fields, with the users and chats it references
/// (forward origin, `via_bot`, new members, …) resolved from the update's
/// lists; its sender and chat come from grammers' peers.
pub(crate) fn message_json(
    message: &Message,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let sender = message.sender().map(|sender| match sender {
        Peer::User(user) => (user_json(user), Value::Null),
        // Anonymous admins and channel posts.
        Peer::Group(_) | Peer::Channel(_) | Peer::Community(_) => (Value::Null, peer_json(sender)),
    });
    let senderless = sender.is_none();
    let chat = message.peer().map(peer_json);
    let has_chat = chat.is_some();
    let known = KnownPeers { chat, sender };
    let mut value = raw_message_json_with(&message.raw, users, chats, known);
    if senderless {
        let chat = has_chat.then(|| value["chat"].clone());
        let (from_user, sender_chat) = senderless_message_sender(&mut value, chat);
        value["from_user"] = from_user;
        value["sender_chat"] = sender_chat;
    }
    value
}

/// The sender of a live message grammers has none for: channel posts
/// (grammers only falls back to the chat in private conversations). Keeps
/// the raw conversion's fallback, the channel itself, as grammers' fuller
/// `chat` peer when there is one.
fn senderless_message_sender(value: &mut Value, chat: Option<Value>) -> (Value, Value) {
    match (&value["sender_chat"], chat) {
        (Value::Null, _) => (value["from_user"].take(), Value::Null),
        (_, Some(chat)) => (Value::Null, chat),
        (_, None) => (Value::Null, value["sender_chat"].take()),
    }
}

/// An `Update` as an envelope: `new_message` / `edited_message` /
/// `callback_query` / `inline_query` / `chosen_inline_result` /
/// `deleted_messages` / `user_status` / `poll` / `chat_member_updated` /
/// `chat_join_request`, else `raw`. `users` and `chats` are the peers it
/// arrived with.
pub(crate) fn update_json(
    update: &Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match update {
        Update::NewMessage(message) => versioned(
            json!({"type": "new_message", "message": message_json(message, users, chats)}),
        ),
        Update::MessageEdited(message) => versioned(
            json!({"type": "edited_message", "message": message_json(message, users, chats)}),
        ),
        Update::CallbackQuery(query) => versioned(json!({
            "type": "callback_query",
            "callback_query": callback_query_json(query),
        })),
        Update::InlineQuery(query) => versioned(json!({
            "type": "inline_query",
            "inline_query": inline_query_json(query),
        })),
        Update::MessageDeleted(deletion) => {
            updates::deleted_messages_json(deletion.channel_id(), deletion.messages())
        }
        Update::InlineSend(send) => match &send.raw {
            tl::enums::Update::BotInlineSend(raw) => updates::chosen_inline_result_json(raw, users),
            _ => raw_envelope(),
        },
        Update::GuestChatQuery(query) => match &query.raw {
            tl::enums::Update::BotGuestChatQuery(raw) => guest_message_json(raw, users, chats),
            _ => raw_envelope(),
        },
        Update::Raw(raw) => raw_update_json(&raw.raw, users, chats),
        _ => raw_envelope(),
    }
}

/// A message that summoned the bot in a chat it is not a member of, as
/// envelope `guest_message`: the message, its `guest_query_id` set, and
/// the messages it references (`reference_messages`, such as the one it
/// replies to).
pub(crate) fn guest_message_json(
    update: &tl::types::UpdateBotGuestChatQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let mut message = raw_message_json(&update.message, users, chats);
    message["guest_query_id"] = json!(update.query_id.to_string());
    let references: Vec<Value> = update
        .reference_messages
        .iter()
        .flatten()
        .map(|reference| raw_message_json(reference, users, chats))
        .collect();
    versioned(json!({
        "type": "guest_message",
        "message": message,
        "reference_messages": references,
    }))
}

/// A raw update (one grammers has no type for) as its envelope: scheduled
/// messages, user statuses, polls, join requests and member changes, else
/// `raw`.
pub(crate) fn raw_update_json(
    update: &tl::enums::Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match update {
        // Scheduled messages reach message handlers, marked as such.
        tl::enums::Update::NewScheduledMessage(update) => {
            let mut message = raw_message_json(&update.message, users, chats);
            message["scheduled"] = json!(true);
            versioned(json!({"type": "new_message", "message": message}))
        }
        tl::enums::Update::UserStatus(status) => updates::user_status_json(status, users),
        tl::enums::Update::MessagePoll(poll) => updates::poll_update_json(poll, users, chats),
        tl::enums::Update::MessagePollVote(vote) => updates::poll_answer_json(vote, users, chats),
        tl::enums::Update::BotChatInviteRequester(request) => {
            updates::chat_join_request_json(request, users, chats)
        }
        tl::enums::Update::Story(update) => stories::story_update_json(update, users, chats),
        tl::enums::Update::ReadStories(update) => stories::stories_read_json(update, users, chats),
        tl::enums::Update::StoriesStealthMode(update) => stories::stealth_mode_update_json(update),
        update @ (tl::enums::Update::SentStoryReaction(_)
        | tl::enums::Update::NewStoryReaction(_)) => {
            stories::story_reaction_update_json(update, users, chats).unwrap_or_else(raw_envelope)
        }
        tl::enums::Update::BotMessageReaction(update) => {
            updates::message_reaction_json(update, users, chats)
        }
        tl::enums::Update::BotMessageReactions(update) => {
            updates::message_reaction_count_json(update, users, chats)
        }
        tl::enums::Update::BotChatBoost(update) => {
            boosts::chat_boost_update_json(update, users, chats)
        }
        tl::enums::Update::BotPrecheckoutQuery(update) => {
            payments::pre_checkout_query_json(update, users)
        }
        tl::enums::Update::BotShippingQuery(update) => payments::shipping_query_json(update, users),
        tl::enums::Update::BotPurchasedPaidMedia(update) => {
            payments::purchased_paid_media_json(update, users)
        }
        tl::enums::Update::ManagedBot(update) => updates::managed_bot_json(update, users),
        tl::enums::Update::BotStarsSubscription(update) => {
            updates::bot_subscription_json(update, users)
        }
        update @ (tl::enums::Update::UserTyping(_)
        | tl::enums::Update::ChatUserTyping(_)
        | tl::enums::Update::ChannelUserTyping(_)) => {
            updates::stopped_message_generation_json(update, users, chats)
                .unwrap_or_else(raw_envelope)
        }
        tl::enums::Update::BotBusinessConnect(update) => {
            business::business_connection_update_json(update, users)
        }
        tl::enums::Update::BotNewBusinessMessage(update) => {
            business::business_message_json(update, users, chats)
        }
        tl::enums::Update::BotEditBusinessMessage(update) => {
            business::edited_business_message_json(update, users, chats)
        }
        tl::enums::Update::BotDeleteBusinessMessage(update) => {
            business::deleted_business_messages_json(update, users, chats)
        }
        tl::enums::Update::NewEphemeralMessage(update) => ephemeral::ephemeral_message_update_json(
            "ephemeral_message",
            &update.message,
            users,
            chats,
        ),
        tl::enums::Update::EditEphemeralMessage(update) => {
            ephemeral::ephemeral_message_update_json(
                "edited_ephemeral_message",
                &update.message,
                users,
                chats,
            )
        }
        tl::enums::Update::EphemeralBotCallbackQuery(update) => {
            ephemeral::ephemeral_callback_query_json(update, users, chats)
        }
        tl::enums::Update::BotWidgetQuery(update) => {
            widgets::widget_query_json(update, users, chats)
        }
        tl::enums::Update::InlineBotWidgetQuery(update) => {
            widgets::inline_widget_query_json(update, users, chats)
        }
        tl::enums::Update::BotWidgetCopyQuery(update) => {
            widgets::shared_widget_query_json(update, users, chats)
        }
        tl::enums::Update::BotProfileWidgetQuery(update) => {
            widgets::profile_widget_query_json(update, users, chats)
        }
        tl::enums::Update::BusinessBotCallbackQuery(update) => {
            business::business_callback_query_json(update, users, chats)
        }
        other => {
            updates::chat_member_updated_json(other, users, chats).unwrap_or_else(raw_envelope)
        }
    }
}

/// The envelope of an update no typed handler takes (raw handlers still
/// get it).
pub(crate) fn raw_envelope() -> Value {
    versioned(json!({"type": "raw", "name": "raw"}))
}

/// Pyrogram's `UserStatus` value and the dates that come with it:
/// `(status, last_online_date, next_offline_date)`.
pub(crate) fn user_status_fields(
    status: Option<&tl::enums::UserStatus>,
) -> (Option<&'static str>, Option<i32>, Option<i32>) {
    match status {
        None => (None, None, None),
        Some(tl::enums::UserStatus::Online(online)) => (Some("online"), None, Some(online.expires)),
        Some(tl::enums::UserStatus::Offline(offline)) => {
            (Some("offline"), Some(offline.was_online), None)
        }
        Some(tl::enums::UserStatus::Recently(_)) => (Some("recently"), None, None),
        Some(tl::enums::UserStatus::LastWeek(_)) => (Some("last_week"), None, None),
        Some(tl::enums::UserStatus::LastMonth(_)) => (Some("last_month"), None, None),
        Some(tl::enums::UserStatus::Empty) => (Some("long_ago"), None, None),
    }
}

/// Deleted message ids and the channel they were in (`None` outside
/// channels, where ids are account-wide), as envelope `deleted_messages`.
pub(crate) fn deleted_messages_json(channel_id: Option<i64>, message_ids: &[i32]) -> Value {
    versioned(json!({
        "type": "deleted_messages",
        "deleted_messages": {
            "chat_id": channel_id.map(marked_channel_id),
            "message_ids": message_ids,
        },
    }))
}

/// A user's new status as envelope `user_status`: the user (its id alone
/// when the update carried no user object) with the status fields.
pub(crate) fn user_status_json(
    update: &tl::types::UpdateUserStatus,
    users: &[tl::enums::User],
) -> Value {
    let mut user = user_or_stub(users, update.user_id);
    let (status, last_online, next_offline) = user_status_fields(Some(&update.status));
    user["status"] = json!(status);
    user["last_online_date"] = json!(last_online);
    user["next_offline_date"] = json!(next_offline);
    versioned(json!({"type": "user_status", "user": user}))
}

/// A poll's new state as envelope `poll`. Without the poll itself (sent
/// only when it changed) the options carry their votes and data but no
/// text, as in Pyrogram.
pub(crate) fn poll_update_json(
    update: &tl::types::UpdateMessagePoll,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let poll = match &update.poll {
        Some(poll) => poll_media_json(
            &tl::types::MessageMediaPoll {
                poll: poll.clone(),
                results: update.results.clone(),
                attached_media: None,
            },
            users,
            chats,
        ),
        None => {
            let tl::enums::PollResults::Results(results) = &update.results;
            let mut chosen = Value::Null;
            let mut correct = Vec::new();
            let mut options = Vec::new();
            for (i, result) in results.results.iter().flatten().enumerate() {
                let tl::enums::PollAnswerVoters::Voters(result) = result;
                if result.chosen {
                    chosen = json!(i);
                }
                if result.correct {
                    correct.push(i);
                }
                options.push(json!({
                    "text": "",
                    "voter_count": result.voters.unwrap_or(0),
                    "data": b64_urlsafe_encode(&result.option),
                    "persistent_id": super::polls::option_persistent_id(&result.option),
                }));
            }
            versioned(json!({
                "id": update.poll_id.to_string(),
                "question": "",
                "options": options,
                "total_voter_count": results.total_voters.unwrap_or(0),
                "is_closed": false,
                "chosen_option_id": chosen,
                // the last correct option, as for a full poll
                "correct_option_id": correct.last(),
                "correct_option_ids": (!correct.is_empty()).then_some(&correct),
            }))
        }
    };
    versioned(json!({"type": "poll", "poll": poll}))
}

/// A user's (or an anonymous admin's, as `voter_chat`) new answer to a
/// non-anonymous poll, as envelope `poll_answer`; empty option lists mean
/// the vote was retracted.
pub(crate) fn poll_answer_json(
    update: &tl::types::UpdateMessagePollVote,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let (user, voter_chat) = raw_sender_json(Some(&update.peer), users, chats);
    let persistent_ids: Vec<Value> = update
        .options
        .iter()
        .map(|option| json!(super::polls::option_persistent_id(option)))
        .collect();
    versioned(json!({
        "type": "poll_answer",
        "poll_answer": {
            "poll_id": update.poll_id.to_string(),
            "user": user,
            "voter_chat": voter_chat,
            "option_ids": update.positions,
            "option_persistent_ids": persistent_ids,
        },
    }))
}

/// A user creating a bot for the bot to manage, or a managed bot's token
/// or owner changing, as envelope `managed_bot` (the Bot API's
/// `ManagedBotUpdated`).
pub(crate) fn managed_bot_json(
    update: &tl::types::UpdateManagedBot,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "managed_bot",
        "managed_bot": {
            "user": user_or_stub(users, update.user_id),
            "bot": user_or_stub(users, update.bot_id),
        },
    }))
}

/// A change to a user's Telegram Star subscription to the bot, as envelope
/// `subscription` (the Bot API's `BotSubscriptionUpdated`): its `state` is
/// `canceled`, `failed` (a payment failed) or `active` (re-enabled).
pub(crate) fn bot_subscription_json(
    update: &tl::types::UpdateBotStarsSubscription,
    users: &[tl::enums::User],
) -> Value {
    let state = if update.canceled {
        "canceled"
    } else if update.payment_failed {
        "failed"
    } else {
        "active"
    };
    versioned(json!({
        "type": "subscription",
        "subscription": {
            "user": user_or_stub(users, update.user_id),
            "invoice_payload": String::from_utf8_lossy(&update.payload),
            "state": state,
        },
    }))
}

/// A user asking the bot to stop generating a message (a typing update
/// whose action stops a draft), as envelope `stopped_message_generation`
/// (the Bot API's `MessageGenerationStopped`); `None` for other typing.
pub(crate) fn stopped_message_generation_json(
    update: &tl::enums::Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<Value> {
    let (peer, thread, action) = match update {
        tl::enums::Update::UserTyping(u) => (
            tl::enums::Peer::User(tl::types::PeerUser { user_id: u.user_id }),
            u.top_msg_id,
            &u.action,
        ),
        tl::enums::Update::ChatUserTyping(u) => (
            tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: u.chat_id }),
            None,
            &u.action,
        ),
        tl::enums::Update::ChannelUserTyping(u) => (
            tl::enums::Peer::Channel(tl::types::PeerChannel {
                channel_id: u.channel_id,
            }),
            u.top_msg_id,
            &u.action,
        ),
        _ => return None,
    };
    let tl::enums::SendMessageAction::SendMessageStopDraftAction(stop) = action else {
        return None;
    };
    Some(versioned(json!({
        "type": "stopped_message_generation",
        "stopped_message_generation": {
            "chat": raw_peer_chat_json(&peer, users, chats),
            "message_thread_id": thread,
            "draft_id": stop.random_id,
        },
    })))
}

/// The inline result a user picked, as envelope `chosen_inline_result`.
pub(crate) fn chosen_inline_result_json(
    update: &tl::types::UpdateBotInlineSend,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "chosen_inline_result",
        "chosen_inline_result": {
            "result_id": update.id,
            "from_user": user_or_stub(users, update.user_id),
            "query": update.query,
            "location": update.geo.as_ref().map(location_media_json),
            "inline_message_id": update.msg_id.as_ref().map(pack_inline_message_id),
        },
    }))
}

/// A member's change in a group or channel as envelope
/// `chat_member_updated`; `old_chat_member`/`new_chat_member` are `null`
/// when the user was not (or is no longer) in the chat.
pub(crate) fn chat_member_updated_json(
    update: &tl::enums::Update,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<Value> {
    let (peer, date, actor_id, old, new, invite, via_chatlist) = match update {
        tl::enums::Update::ChatParticipant(u) => (
            tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: u.chat_id }),
            u.date,
            u.actor_id,
            u.prev_participant
                .as_ref()
                .map(|p| chat_member_json(p, users)),
            u.new_participant
                .as_ref()
                .map(|p| chat_member_json(p, users)),
            u.invite.as_ref(),
            false,
        ),
        tl::enums::Update::ChannelParticipant(u) => (
            tl::enums::Peer::Channel(tl::types::PeerChannel {
                channel_id: u.channel_id,
            }),
            u.date,
            u.actor_id,
            u.prev_participant
                .as_ref()
                .map(|p| channel_member_json(p, users, chats)),
            u.new_participant
                .as_ref()
                .map(|p| channel_member_json(p, users, chats)),
            u.invite.as_ref(),
            u.via_chatlist,
        ),
        _ => return None,
    };
    Some(versioned(json!({
        "type": "chat_member_updated",
        "chat_member_updated": {
            "chat": raw_peer_chat_json(&peer, users, chats),
            "from_user": user_or_stub(users, actor_id),
            "date": date,
            "old_chat_member": old,
            "new_chat_member": new,
            "invite_link": invite.and_then(|invite| invite_link_json(invite, Some(users))),
            // past Pyrogram 2.0.106: a join approved without an invite link
            // comes with the public-join-requests placeholder
            "via_join_request": matches!(
                invite,
                Some(tl::enums::ExportedChatInvite::ChatInvitePublicJoinRequests)
            ),
            "via_chat_folder_invite_link": via_chatlist,
        },
    })))
}

/// A user's request to join a chat as envelope `chat_join_request`.
pub(crate) fn chat_join_request_json(
    update: &tl::types::UpdateBotChatInviteRequester,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "type": "chat_join_request",
        "chat_join_request": {
            "chat": raw_peer_chat_json(&update.peer, users, chats),
            "from_user": find_user(users, update.user_id)
                .map(raw_user_json)
                .unwrap_or_else(|| user_or_stub(users, update.user_id)),
            "date": update.date,
            "bio": (!update.about.is_empty()).then_some(&update.about),
            "invite_link": invite_link_json(&update.invite, Some(users)),
            "query_id": update.query_id.map(|id| id.to_string()),
        },
    }))
}

/// Reactions as a list of `{"emoji"}` / `{"custom_emoji_id"}` (paid ones
/// left out, as on messages).
fn reaction_list(reactions: &[tl::enums::Reaction]) -> Vec<Value> {
    reactions.iter().filter_map(reaction_json).collect()
}

/// A change of the reactions one user (or an anonymous admin, as
/// `actor_chat`) put on a message, as envelope `message_reaction`.
pub(crate) fn message_reaction_json(
    update: &tl::types::UpdateBotMessageReaction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let (user, actor_chat) = raw_sender_json(Some(&update.actor), users, chats);
    versioned(json!({
        "type": "message_reaction",
        "message_reaction": {
            "chat": raw_peer_chat_json(&update.peer, users, chats),
            "message_id": update.msg_id,
            "date": update.date,
            "user": user,
            "actor_chat": actor_chat,
            "old_reaction": reaction_list(&update.old_reactions),
            "new_reaction": reaction_list(&update.new_reactions),
        },
    }))
}

/// The new anonymous reaction counts of a message, as envelope
/// `message_reaction_count`.
pub(crate) fn message_reaction_count_json(
    update: &tl::types::UpdateBotMessageReactions,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let reactions: Vec<Value> = update
        .reactions
        .iter()
        .filter_map(|tl::enums::ReactionCount::Count(count)| {
            let mut reaction = reaction_json(&count.reaction)?;
            reaction["count"] = json!(count.count);
            Some(reaction)
        })
        .collect();
    versioned(json!({
        "type": "message_reaction_count",
        "message_reaction_count": {
            "chat": raw_peer_chat_json(&update.peer, users, chats),
            "message_id": update.msg_id,
            "date": update.date,
            "reactions": reactions,
        },
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A live channel post keeps the channel as its sender (grammers has
    /// none), as grammers' peer when it resolved one.
    #[test]
    fn live_channel_posts_are_sent_by_the_channel() {
        let mut post = bare_message(6, -1000000000007, "news", false);
        post.post = true;
        let raw = raw_message_json(&tl::enums::Message::Message(post), &[], &[]);
        let full = json!({"id": -1000000000007_i64, "type": "channel", "title": "News"});
        let (from_user, chat) = senderless_message_sender(&mut raw.clone(), Some(full.clone()));
        assert_eq!((from_user, chat), (Value::Null, full));
        let (from_user, chat) = senderless_message_sender(&mut raw.clone(), None);
        assert_eq!(from_user, Value::Null);
        assert_eq!(chat["id"], json!(-1000000000007_i64));

        let private = raw_message_json(
            &tl::enums::Message::Message(bare_message(4, 42, "hi", false)),
            &[user(42)],
            &[],
        );
        let (from_user, chat) = senderless_message_sender(&mut private.clone(), None);
        assert_eq!((from_user["id"].clone(), chat), (json!(42), Value::Null));
    }

    fn user(id: i64) -> tl::enums::User {
        let mut user = super::super::tests::raw_user(None);
        if let tl::enums::User::User(u) = &mut user {
            u.id = id;
        }
        user
    }

    #[test]
    fn statuses_map_onto_pyrogram_values_and_dates() {
        let online = tl::enums::UserStatus::Online(tl::types::UserStatusOnline { expires: 9 });
        assert_eq!(
            user_status_fields(Some(&online)),
            (Some("online"), None, Some(9))
        );
        let offline =
            tl::enums::UserStatus::Offline(tl::types::UserStatusOffline { was_online: 7 });
        assert_eq!(
            user_status_fields(Some(&offline)),
            (Some("offline"), Some(7), None)
        );
        assert_eq!(
            user_status_fields(Some(&tl::enums::UserStatus::Empty)).0,
            Some("long_ago")
        );
        assert_eq!(user_status_fields(None), (None, None, None));

        let update = tl::types::UpdateUserStatus {
            user_id: 42,
            status: online,
        };
        let envelope = user_status_json(&update, &[user(42)]);
        assert_eq!(envelope["type"], "user_status");
        assert_eq!(envelope["user"]["first_name"], "Alice");
        assert_eq!(envelope["user"]["status"], "online");
        assert_eq!(envelope["user"]["next_offline_date"], 9);
        assert_eq!(user_status_json(&update, &[])["user"]["id"], 42);
    }

    #[test]
    fn deleted_messages_carry_the_marked_channel() {
        let envelope = deleted_messages_json(Some(1234), &[5, 6]);
        assert_eq!(envelope["deleted_messages"]["chat_id"], -1000000001234_i64);
        assert_eq!(envelope["deleted_messages"]["message_ids"], json!([5, 6]));
        assert!(deleted_messages_json(None, &[5])["deleted_messages"]["chat_id"].is_null());
    }

    /// A quiz with several correct options reports the last one as
    /// `correct_option_id`, with or without the poll in the update.
    #[test]
    fn a_poll_update_without_the_poll_picks_the_last_correct_option() {
        let voters = |option: u8| {
            tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
                chosen: false,
                correct: true,
                option: vec![option],
                voters: Some(1),
                recent_voters: None,
            })
        };
        let update = tl::types::UpdateMessagePoll {
            peer: None,
            msg_id: None,
            top_msg_id: None,
            poll_id: 78,
            poll: None,
            results: tl::enums::PollResults::Results(Box::new(tl::types::PollResults {
                min: false,
                has_unread_votes: false,
                can_view_stats: false,
                results: Some(vec![voters(0), voters(1)]),
                total_voters: Some(2),
                recent_voters: None,
                solution: None,
                solution_entities: None,
                solution_media: None,
            })),
        };
        let poll = &poll_update_json(&update, &[], &[])["poll"];
        assert_eq!(poll["correct_option_id"], 1);
        assert_eq!(poll["correct_option_ids"], json!([0, 1]));
    }

    #[test]
    fn a_poll_update_without_the_poll_keeps_the_votes() {
        let update = tl::types::UpdateMessagePoll {
            peer: None,
            msg_id: None,
            top_msg_id: None,
            poll_id: 77,
            poll: None,
            results: tl::enums::PollResults::Results(Box::new(tl::types::PollResults {
                min: false,
                has_unread_votes: false,
                can_view_stats: false,
                results: Some(vec![tl::enums::PollAnswerVoters::Voters(
                    tl::types::PollAnswerVoters {
                        chosen: true,
                        correct: false,
                        option: vec![0],
                        voters: Some(3),
                        recent_voters: None,
                    },
                )]),
                total_voters: Some(3),
                recent_voters: None,
                solution: None,
                solution_entities: None,
                solution_media: None,
            })),
        };
        let poll = &poll_update_json(&update, &[], &[])["poll"];
        assert_eq!(poll["id"], "77");
        assert_eq!(poll["chosen_option_id"], 0);
        assert_eq!(poll["options"][0]["voter_count"], 3);
        assert_eq!(poll["total_voter_count"], 3);
    }

    #[test]
    fn member_updates_and_join_requests_name_the_chat_and_users() {
        let update = tl::enums::Update::ChannelParticipant(tl::types::UpdateChannelParticipant {
            via_chatlist: false,
            channel_id: 1234,
            date: 10,
            actor_id: 42,
            user_id: 43,
            prev_participant: None,
            new_participant: Some(tl::enums::ChannelParticipant::Participant(
                tl::types::ChannelParticipant {
                    user_id: 43,
                    date: 10,
                    subscription_until_date: None,
                    rank: None,
                },
            )),
            invite: None,
            qts: 0,
        });
        let envelope = chat_member_updated_json(&update, &[user(42), user(43)], &[]).unwrap();
        let updated = &envelope["chat_member_updated"];
        assert_eq!(updated["chat"]["id"], -1000000001234_i64);
        assert_eq!(updated["from_user"]["id"], 42);
        assert!(updated["old_chat_member"].is_null());
        assert_eq!(updated["new_chat_member"]["status"], "member");
        assert_eq!(updated["new_chat_member"]["user"]["id"], 43);
        assert_eq!(updated["via_join_request"], false);
        assert_eq!(updated["via_chat_folder_invite_link"], false);
        assert!(updated["new_chat_member"]["tag"].is_null());

        let request = tl::types::UpdateBotChatInviteRequester {
            peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 1234 }),
            date: 11,
            user_id: 42,
            about: String::new(),
            invite: tl::enums::ExportedChatInvite::ChatInvitePublicJoinRequests,
            qts: 0,
            query_id: None,
        };
        let request = &chat_join_request_json(&request, &[user(42)], &[])["chat_join_request"];
        assert_eq!(request["from_user"]["id"], 42);
        assert!(request["bio"].is_null());
        assert!(request["invite_link"].is_null());
        assert!(request["query_id"].is_null());
        assert_eq!(request["date"], 11);
    }

    #[test]
    fn chosen_inline_results_pack_the_message_id() {
        let update = tl::types::UpdateBotInlineSend {
            user_id: 42,
            query: "q".into(),
            geo: None,
            id: "r1".into(),
            msg_id: Some(tl::enums::InputBotInlineMessageId::Id(
                tl::types::InputBotInlineMessageId {
                    dc_id: 2,
                    id: 123456789,
                    access_hash: -42,
                },
            )),
        };
        let result = &chosen_inline_result_json(&update, &[user(42)])["chosen_inline_result"];
        assert_eq!(result["result_id"], "r1");
        assert_eq!(result["inline_message_id"], "AgAAABXNWwcAAAAA1v________8");
        assert_eq!(result["from_user"]["first_name"], "Alice");
        assert!(result["location"].is_null());
    }

    fn emoji(emoticon: &str) -> tl::enums::Reaction {
        tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
            emoticon: emoticon.into(),
        })
    }

    #[test]
    fn message_reactions_name_the_user_and_both_sets() {
        let update = tl::types::UpdateBotMessageReaction {
            peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            msg_id: 7,
            date: 11,
            actor: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            old_reactions: vec![emoji("👍")],
            new_reactions: vec![
                tl::enums::Reaction::CustomEmoji(tl::types::ReactionCustomEmoji { document_id: 5 }),
                tl::enums::Reaction::Paid,
            ],
            qts: 1,
        };
        let value = message_reaction_json(&update, &[user(42)], &[]);
        assert_eq!(value["type"], "message_reaction");
        let reaction = &value["message_reaction"];
        assert_eq!(reaction["message_id"], 7);
        assert_eq!(reaction["user"]["id"], 42);
        assert!(reaction["actor_chat"].is_null());
        assert_eq!(reaction["chat"]["type"], "private");
        assert_eq!(reaction["old_reaction"], json!([{"emoji": "👍"}]));
        assert_eq!(reaction["new_reaction"], json!([{"custom_emoji_id": 5}]));
    }

    #[test]
    fn poll_votes_name_the_voter_and_options() {
        let update = tl::types::UpdateMessagePollVote {
            poll_id: 99,
            peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            options: vec![vec![1], vec![2]],
            positions: vec![1, 2],
            qts: 1,
        };
        let value = poll_answer_json(&update, &[user(42)], &[]);
        assert_eq!(value["type"], "poll_answer");
        let answer = &value["poll_answer"];
        assert_eq!(answer["poll_id"], "99");
        assert_eq!(answer["user"]["id"], 42);
        assert!(answer["voter_chat"].is_null());
        assert_eq!(answer["option_ids"], json!([1, 2]));
        assert_eq!(answer["option_persistent_ids"].as_array().unwrap().len(), 2);

        let retracted = tl::types::UpdateMessagePollVote {
            peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
            options: vec![],
            positions: vec![],
            ..update
        };
        let answer = &poll_answer_json(&retracted, &[], &[])["poll_answer"];
        assert!(answer["user"].is_null());
        assert_eq!(answer["voter_chat"]["id"], -1000000000007i64);
        assert_eq!(answer["option_ids"], json!([]));
    }

    #[test]
    fn managed_bots_name_the_creator_and_the_bot() {
        let update = tl::types::UpdateManagedBot {
            user_id: 42,
            bot_id: 43,
            qts: 1,
        };
        let value = managed_bot_json(&update, &[user(42), user(43)]);
        assert_eq!(value["type"], "managed_bot");
        assert_eq!(value["managed_bot"]["user"]["id"], 42);
        assert_eq!(value["managed_bot"]["bot"]["id"], 43);
    }

    #[test]
    fn subscription_changes_carry_their_state() {
        let mut update = tl::types::UpdateBotStarsSubscription {
            canceled: true,
            payment_failed: false,
            restored: false,
            user_id: 42,
            payload: b"plan-1".to_vec(),
            qts: 1,
        };
        let value = bot_subscription_json(&update, &[]);
        assert_eq!(value["type"], "subscription");
        assert_eq!(value["subscription"]["state"], "canceled");
        assert_eq!(value["subscription"]["invoice_payload"], "plan-1");
        assert_eq!(value["subscription"]["user"]["id"], 42);
        update.canceled = false;
        update.payment_failed = true;
        assert_eq!(
            bot_subscription_json(&update, &[])["subscription"]["state"],
            "failed"
        );
        update.payment_failed = false;
        update.restored = true;
        assert_eq!(
            bot_subscription_json(&update, &[])["subscription"]["state"],
            "active"
        );
    }

    #[test]
    fn stopped_drafts_are_stopped_message_generations() {
        let update = tl::enums::Update::UserTyping(tl::types::UpdateUserTyping {
            user_id: 42,
            top_msg_id: Some(5),
            action: tl::enums::SendMessageAction::SendMessageStopDraftAction(
                tl::types::SendMessageStopDraftAction { random_id: 77 },
            ),
        });
        let value = stopped_message_generation_json(&update, &[user(42)], &[]).unwrap();
        assert_eq!(value["type"], "stopped_message_generation");
        let stopped = &value["stopped_message_generation"];
        assert_eq!(stopped["chat"]["id"], 42);
        assert_eq!(stopped["message_thread_id"], 5);
        assert_eq!(stopped["draft_id"], 77);

        let typing = tl::enums::Update::UserTyping(tl::types::UpdateUserTyping {
            user_id: 42,
            top_msg_id: None,
            action: tl::enums::SendMessageAction::SendMessageTypingAction,
        });
        assert!(stopped_message_generation_json(&typing, &[], &[]).is_none());
    }

    #[test]
    fn reaction_counts_list_each_reaction() {
        let update = tl::types::UpdateBotMessageReactions {
            peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
            msg_id: 3,
            date: 11,
            reactions: vec![tl::enums::ReactionCount::Count(tl::types::ReactionCount {
                chosen_order: None,
                reaction: emoji("🔥"),
                count: 4,
            })],
            qts: 1,
        };
        let value = message_reaction_count_json(&update, &[], &[]);
        assert_eq!(value["type"], "message_reaction_count");
        let counts = &value["message_reaction_count"];
        assert_eq!(counts["chat"]["id"], -1000000000007i64);
        assert_eq!(counts["reactions"], json!([{"emoji": "🔥", "count": 4}]));
    }

    #[test]
    fn guest_messages_carry_their_query_id_and_references() {
        use crate::convert::bare_message;
        let mut message = bare_message(5, -1000000000007, "@bot what's this?", false);
        message.reply_to = Some(tl::enums::MessageReplyHeader::Header(
            tl::types::MessageReplyHeader {
                reply_to_scheduled: false,
                forum_topic: false,
                quote: false,
                reply_to_ephemeral: false,
                reply_to_msg_id: Some(4),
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
            },
        ));
        let update = tl::types::UpdateBotGuestChatQuery {
            query_id: 123,
            message: tl::enums::Message::Message(message),
            reference_messages: Some(vec![tl::enums::Message::Message(bare_message(
                4,
                -1000000000007,
                "a photo",
                false,
            ))]),
            qts: 1,
        };
        let value = guest_message_json(&update, &[], &[]);
        assert_eq!(value["type"], "guest_message");
        assert_eq!(value["message"]["guest_query_id"], "123");
        assert_eq!(value["message"]["reply_to_message_id"], 4);
        assert_eq!(value["reference_messages"][0]["id"], 4);
        assert!(value["reference_messages"][0]["guest_query_id"].is_null());

        let alone = tl::types::UpdateBotGuestChatQuery {
            reference_messages: None,
            ..update
        };
        assert_eq!(
            guest_message_json(&alone, &[], &[])["reference_messages"],
            json!([])
        );
    }
}
