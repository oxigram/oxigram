//! Chat boosts (past Pyrogram 2.0.106): boosts added to or removed from a
//! chat a bot administers, the boosts one user gave a chat, and, for user
//! accounts, a chat's boost status and boosts and the account's own boost
//! slots.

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

/// A page of a chat's boosts as schema `boosts_page`: the boosts, how
/// many there are in all, and the offset of the next page (`null` at the
/// end).
pub(crate) fn boosts_page_json(list: &tl::enums::premium::BoostsList) -> Value {
    let tl::enums::premium::BoostsList::List(list) = list;
    versioned(json!({
        "count": list.count,
        "boosts": list
            .boosts
            .iter()
            .map(|boost| boost_json(boost, &list.users))
            .collect::<Vec<_>>(),
        "next_offset": list.next_offset.as_deref().filter(|offset| !offset.is_empty()),
    }))
}

/// A giveaway paid for in advance, as schema `prepaid_giveaway`: Telegram
/// Premium months or Telegram Stars for `quantity` winners.
fn prepaid_giveaway_json(giveaway: &tl::enums::PrepaidGiveaway) -> Value {
    match giveaway {
        tl::enums::PrepaidGiveaway::Giveaway(g) => versioned(json!({
            "id": g.id.to_string(),
            "winner_count": g.quantity,
            "month_count": g.months,
            "date": g.date,
        })),
        tl::enums::PrepaidGiveaway::PrepaidStarsGiveaway(g) => versioned(json!({
            "id": g.id.to_string(),
            "winner_count": g.quantity,
            "star_count": g.stars,
            "boost_count": g.boosts,
            "date": g.date,
        })),
    }
}

/// A chat's boost status as schema `chat_boost_status`
/// (`premium.boostsStatus`).
pub(crate) fn boosts_status_json(status: &tl::enums::premium::BoostsStatus) -> Value {
    let tl::enums::premium::BoostsStatus::Status(s) = status;
    let (premium_member_count, premium_member_percentage) = match &s.premium_audience {
        Some(tl::enums::StatsPercentValue::Value(audience)) => {
            let percentage = if audience.total > 0.0 {
                audience.part / audience.total * 100.0
            } else {
                0.0
            };
            (json!(audience.part as i64), json!(percentage))
        }
        None => (Value::Null, Value::Null),
    };
    versioned(json!({
        "level": s.level,
        "boost_count": s.boosts,
        "gift_code_boost_count": s.gift_boosts.unwrap_or(0),
        "current_level_boost_count": s.current_level_boosts,
        "next_level_boost_count": s.next_level_boosts,
        "premium_member_count": premium_member_count,
        "premium_member_percentage": premium_member_percentage,
        "boost_url": s.boost_url,
        "is_boosted": s.my_boost,
        "applied_slot_ids": s.my_boost_slots.clone().unwrap_or_default(),
        "prepaid_giveaways": s
            .prepaid_giveaways
            .iter()
            .flatten()
            .map(prepaid_giveaway_json)
            .collect::<Vec<_>>(),
    }))
}

/// The account's boost slots as a list of schema `my_boost`: each slot's
/// boosted chat (`null` for a free slot), when it was applied and expires,
/// and until when it can't be moved.
pub(crate) fn my_boosts_json(boosts: &tl::enums::premium::MyBoosts) -> Value {
    let tl::enums::premium::MyBoosts::Boosts(boosts) = boosts;
    let slots: Vec<Value> = boosts
        .my_boosts
        .iter()
        .map(|tl::enums::MyBoost::Boost(b)| {
            versioned(json!({
                "slot": b.slot,
                "chat": b
                    .peer
                    .as_ref()
                    .map(|peer| raw_peer_chat_json(peer, &boosts.users, &boosts.chats)),
                "date": b.date,
                "expiration_date": b.expires,
                "cooldown_until_date": b.cooldown_until_date,
            }))
        })
        .collect();
    Value::from(slots)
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

    #[test]
    fn boost_pages_carry_their_offset() {
        let page = |next_offset: Option<&str>| {
            boosts_page_json(&tl::enums::premium::BoostsList::List(
                tl::types::premium::BoostsList {
                    count: 7,
                    boosts: vec![tl::enums::Boost::Boost(boost())],
                    next_offset: next_offset.map(str::to_string),
                    users: vec![],
                },
            ))
        };
        let value = page(Some("abc"));
        assert_eq!(
            (value["count"].clone(), value["next_offset"].clone()),
            (json!(7), json!("abc"))
        );
        assert_eq!(value["boosts"][0]["source"]["source"], "premium");
        assert!(page(Some("")).get("next_offset").unwrap().is_null());
        assert!(page(None)["next_offset"].is_null());
    }

    #[test]
    fn boost_statuses() {
        let status = tl::enums::premium::BoostsStatus::Status(tl::types::premium::BoostsStatus {
            my_boost: true,
            level: 2,
            current_level_boosts: 10,
            boosts: 14,
            gift_boosts: Some(4),
            next_level_boosts: Some(20),
            premium_audience: Some(tl::enums::StatsPercentValue::Value(
                tl::types::StatsPercentValue {
                    part: 25.0,
                    total: 200.0,
                },
            )),
            boost_url: "https://t.me/boost/chan".into(),
            prepaid_giveaways: Some(vec![
                tl::enums::PrepaidGiveaway::Giveaway(tl::types::PrepaidGiveaway {
                    id: 9,
                    months: 3,
                    quantity: 10,
                    date: 100,
                }),
                tl::enums::PrepaidGiveaway::PrepaidStarsGiveaway(tl::types::PrepaidStarsGiveaway {
                    id: 10,
                    stars: 5000,
                    quantity: 5,
                    boosts: 50,
                    date: 200,
                }),
            ]),
            my_boost_slots: Some(vec![1]),
        });
        let value = boosts_status_json(&status);
        assert_eq!(value["level"], 2);
        assert_eq!(value["boost_count"], 14);
        assert_eq!(value["gift_code_boost_count"], 4);
        assert_eq!(value["premium_member_count"], 25);
        assert_eq!(value["premium_member_percentage"], 12.5);
        assert_eq!(value["is_boosted"], true);
        assert_eq!(value["applied_slot_ids"], json!([1]));
        assert_eq!(value["prepaid_giveaways"][0]["month_count"], 3);
        assert_eq!(value["prepaid_giveaways"][1]["star_count"], 5000);
        assert_eq!(value["prepaid_giveaways"][1]["id"], "10");
    }

    #[test]
    fn my_boosts_name_their_chats() {
        let boosts = tl::enums::premium::MyBoosts::Boosts(tl::types::premium::MyBoosts {
            my_boosts: vec![
                tl::enums::MyBoost::Boost(tl::types::MyBoost {
                    slot: 1,
                    peer: Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
                        channel_id: 5,
                    })),
                    date: 10,
                    expires: 20,
                    cooldown_until_date: Some(15),
                }),
                tl::enums::MyBoost::Boost(tl::types::MyBoost {
                    slot: 2,
                    peer: None,
                    date: 0,
                    expires: 0,
                    cooldown_until_date: None,
                }),
            ],
            chats: vec![],
            users: vec![],
        });
        let value = my_boosts_json(&boosts);
        assert_eq!(value[0]["chat"]["id"], -1000000000005i64);
        assert_eq!(value[0]["cooldown_until_date"], 15);
        assert!(value[1]["chat"].is_null());
    }
}
