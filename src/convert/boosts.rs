//! Chat boosts (past Pyrogram 2.0.106): boosts added to or removed from a
//! chat a bot administers, and the boosts one user gave a chat.

use std::time::{SystemTime, UNIX_EPOCH};

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// Where a boost came from, as schema `chat_boost_source` (the Bot API's
/// `ChatBoostSource`): `premium`, `gift_code` or `giveaway`.
fn boost_source_json(boost: &tl::types::Boost, users: &[tl::enums::User]) -> Value {
    let user = boost.user_id.map(|id| user_or_stub(users, id));
    if boost.giveaway {
        let mut source = json!({
            "source": "giveaway",
            "giveaway_message_id": boost.giveaway_msg_id.unwrap_or(0),
        });
        if let Some(stars) = boost.stars.filter(|&stars| stars > 0) {
            source["prize_star_count"] = json!(stars);
        }
        match user {
            Some(user) => source["user"] = user,
            None if boost.unclaimed => source["is_unclaimed"] = json!(true),
            None => {}
        }
        versioned(source)
    } else {
        let kind = if boost.gift { "gift_code" } else { "premium" };
        versioned(json!({"source": kind, "user": user}))
    }
}

/// A boost as schema `chat_boost` (the Bot API's `ChatBoost`).
pub(crate) fn boost_json(boost: &tl::enums::Boost, users: &[tl::enums::User]) -> Value {
    let tl::enums::Boost::Boost(b) = boost;
    versioned(json!({
        "boost_id": b.id,
        "add_date": b.date,
        "expiration_date": b.expires,
        "source": boost_source_json(b, users),
    }))
}

/// A boost added to or changed in a chat, as envelope `chat_boost`, or one
/// that no longer counts (it expires by `now`, as telegram-bot-api tells
/// them apart) as envelope `removed_chat_boost`.
pub(crate) fn chat_boost_update_json_at(
    update: &tl::types::UpdateBotChatBoost,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
    now: i64,
) -> Value {
    let chat = raw_peer_chat_json(&update.peer, users, chats);
    let tl::enums::Boost::Boost(b) = &update.boost;
    if i64::from(b.expires) <= now {
        versioned(json!({
            "type": "removed_chat_boost",
            "removed_chat_boost": {
                "chat": chat,
                "boost_id": b.id,
                "remove_date": b.date,
                "source": boost_source_json(b, users),
            },
        }))
    } else {
        versioned(json!({
            "type": "chat_boost",
            "chat_boost": {"chat": chat, "boost": boost_json(&update.boost, users)},
        }))
    }
}

/// [`chat_boost_update_json_at`] as of now.
pub(crate) fn chat_boost_update_json(
    update: &tl::types::UpdateBotChatBoost,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or(0, |elapsed| elapsed.as_secs() as i64);
    chat_boost_update_json_at(update, users, chats, now)
}

/// A user's boosts of a chat as schema `user_chat_boosts` (the Bot API's
/// `UserChatBoosts`).
pub(crate) fn user_chat_boosts_json(list: &tl::enums::premium::BoostsList) -> Value {
    let tl::enums::premium::BoostsList::List(list) = list;
    versioned(json!({
        "boosts": list
            .boosts
            .iter()
            .map(|boost| boost_json(boost, &list.users))
            .collect::<Vec<_>>(),
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn boost() -> tl::types::Boost {
        tl::types::Boost {
            gift: false,
            giveaway: false,
            unclaimed: false,
            id: "b1".into(),
            user_id: Some(42),
            giveaway_msg_id: None,
            date: 100,
            expires: 200,
            used_gift_slug: None,
            multiplier: None,
            stars: None,
        }
    }

    fn update(boost: tl::types::Boost) -> tl::types::UpdateBotChatBoost {
        tl::types::UpdateBotChatBoost {
            peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
            boost: tl::enums::Boost::Boost(boost),
            qts: 1,
        }
    }

    #[test]
    fn boosts_that_still_count_are_chat_boosts() {
        let value = chat_boost_update_json_at(&update(boost()), &[], &[], 150);
        assert_eq!(value["type"], "chat_boost");
        let updated = &value["chat_boost"];
        assert_eq!(updated["chat"]["id"], -1000000000007i64);
        let boost = &updated["boost"];
        assert_eq!(boost["boost_id"], "b1");
        assert_eq!(
            (boost["add_date"].clone(), boost["expiration_date"].clone()),
            (json!(100), json!(200))
        );
        assert_eq!(boost["source"]["source"], "premium");
        assert_eq!(boost["source"]["user"]["id"], 42);
    }

    #[test]
    fn expired_boosts_are_removed_boosts() {
        let mut gift = boost();
        gift.gift = true;
        gift.expires = 0;
        let value = chat_boost_update_json_at(&update(gift), &[], &[], 150);
        assert_eq!(value["type"], "removed_chat_boost");
        let removed = &value["removed_chat_boost"];
        assert_eq!(removed["boost_id"], "b1");
        assert_eq!(removed["remove_date"], 100);
        assert_eq!(removed["source"]["source"], "gift_code");
    }

    #[test]
    fn giveaway_sources_carry_their_prize() {
        let mut giveaway = boost();
        giveaway.giveaway = true;
        giveaway.unclaimed = true;
        giveaway.user_id = None;
        giveaway.giveaway_msg_id = Some(9);
        giveaway.stars = Some(500);
        let tl_boost = tl::enums::Boost::Boost(giveaway.clone());
        let source = &boost_json(&tl_boost, &[])["source"];
        assert_eq!(source["source"], "giveaway");
        assert_eq!(source["giveaway_message_id"], 9);
        assert_eq!(source["prize_star_count"], 500);
        assert_eq!(source["is_unclaimed"], true);
        assert!(source.get("user").is_none());

        giveaway.user_id = Some(42);
        giveaway.stars = None;
        let tl_boost = tl::enums::Boost::Boost(giveaway);
        let source = &boost_json(&tl_boost, &[])["source"];
        assert_eq!(source["user"]["id"], 42);
        assert!(source.get("is_unclaimed").is_none());
        assert!(source.get("prize_star_count").is_none());
    }

    #[test]
    fn user_boosts_list_every_boost() {
        let list = tl::enums::premium::BoostsList::List(tl::types::premium::BoostsList {
            count: 1,
            boosts: vec![tl::enums::Boost::Boost(boost())],
            next_offset: None,
            users: vec![],
        });
        let value = user_chat_boosts_json(&list);
        assert_eq!(value["boosts"][0]["boost_id"], "b1");
    }
}
