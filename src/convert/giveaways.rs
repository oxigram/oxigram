//! Giveaways and boosts (past Pyrogram 2.0.106): giveaway and
//! giveaway-winners media, and the giveaway-created, giveaway-completed and
//! boost-added service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

pub(crate) const MEDIA_KIND_GIVEAWAY: &str = "giveaway";
pub(crate) const MEDIA_KIND_GIVEAWAY_WINNERS: &str = "giveaway_winners";

fn channel_json(channel_id: i64, users: &[tl::enums::User], chats: &[tl::enums::Chat]) -> Value {
    let peer = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id });
    raw_peer_chat_json(&peer, users, chats)
}

/// A `messageMediaGiveaway` as schema `giveaway`.
pub(crate) fn giveaway_json(
    media: &tl::types::MessageMediaGiveaway,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "chats": media
            .channels
            .iter()
            .map(|&id| channel_json(id, users, chats))
            .collect::<Vec<_>>(),
        "winners_selection_date": media.until_date,
        "winner_count": media.quantity,
        "only_new_members": media.only_new_subscribers,
        "has_public_winners": media.winners_are_visible,
        "prize_description": media.prize_description,
        "country_codes": media.countries_iso2,
        "prize_star_count": media.stars,
        "premium_subscription_month_count": media.months,
    }))
}

/// A `messageMediaGiveawayResults` as schema `giveaway_winners`.
pub(crate) fn giveaway_winners_json(
    media: &tl::types::MessageMediaGiveawayResults,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    versioned(json!({
        "chat": channel_json(media.channel_id, users, chats),
        "giveaway_message_id": media.launch_msg_id,
        "winners_selection_date": media.until_date,
        "winner_count": media.winners_count,
        "winners": media
            .winners
            .iter()
            .map(|&id| user_or_stub(users, id))
            .collect::<Vec<_>>(),
        "additional_chat_count": media.additional_peers_count,
        "prize_star_count": media.stars,
        "premium_subscription_month_count": media.months,
        "unclaimed_prize_count": media.unclaimed_count,
        "only_new_members": media.only_new_subscribers,
        "was_refunded": media.refunded,
        "prize_description": media.prize_description,
    }))
}

/// The `(service kind, value)` of a giveaway or boost action.
pub(crate) fn action_fields(action: &tl::enums::MessageAction) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        A::GiveawayLaunch(a) => ("giveaway_created", json!({"prize_star_count": a.stars})),
        A::GiveawayResults(a) => (
            "giveaway_completed",
            json!({
                "winner_count": a.winners_count,
                "unclaimed_prize_count": a.unclaimed_count,
                "is_star_giveaway": a.stars,
            }),
        ),
        A::BoostApply(a) => ("boost_added", json!({"boost_count": a.boosts})),
        _ => return None,
    })
}

/// A `payments.giveawayInfo` as schema `giveaway_info`: an ongoing
/// giveaway and whether the account takes part, or a finished one and
/// whether it won.
pub(crate) fn giveaway_info_json(info: &tl::enums::payments::GiveawayInfo) -> Value {
    match info {
        tl::enums::payments::GiveawayInfo::Info(i) => versioned(json!({
            "is_completed": false,
            "creation_date": i.start_date,
            "is_participating": i.participating,
            "is_preparing_results": i.preparing_results,
            "joined_too_early_date": i.joined_too_early_date,
            "admin_disallowed_chat_id": i.admin_disallowed_chat_id.map(marked_channel_id),
            "disallowed_country": i.disallowed_country,
        })),
        tl::enums::payments::GiveawayInfo::Results(r) => versioned(json!({
            "is_completed": true,
            "creation_date": r.start_date,
            "actual_winners_selection_date": r.finish_date,
            "is_winner": r.winner,
            "was_refunded": r.refunded,
            "gift_code": r.gift_code_slug,
            "prize_star_count": r.stars_prize,
            "winner_count": r.winners_count,
            "activation_count": r.activated_count,
        })),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn giveaways() {
        let media = tl::types::MessageMediaGiveaway {
            only_new_subscribers: true,
            winners_are_visible: false,
            channels: vec![9],
            countries_iso2: Some(vec!["BR".into()]),
            prize_description: None,
            quantity: 3,
            months: None,
            stars: Some(500),
            until_date: 100,
        };
        let value = giveaway_json(&media, &[], &[]);
        assert_eq!(value["chats"][0]["id"], -1_000_000_000_009_i64);
        assert_eq!(value["winner_count"], 3);
        assert_eq!(value["country_codes"], json!(["BR"]));
        assert_eq!(value["prize_star_count"], 500);
        assert_eq!(value["only_new_members"], true);
    }

    #[test]
    fn giveaway_winners() {
        let media = tl::types::MessageMediaGiveawayResults {
            only_new_subscribers: false,
            refunded: false,
            channel_id: 9,
            additional_peers_count: None,
            launch_msg_id: 5,
            winners_count: 2,
            unclaimed_count: 0,
            winners: vec![7, 8],
            months: Some(3),
            stars: None,
            prize_description: Some("cake".into()),
            until_date: 100,
        };
        let value = giveaway_winners_json(&media, &[], &[]);
        assert_eq!(value["giveaway_message_id"], 5);
        assert_eq!(value["winners"][1]["id"], 8);
        assert_eq!(value["premium_subscription_month_count"], 3);
    }

    #[test]
    fn giveaway_and_boost_services() {
        let (kind, value) = action_fields(&tl::enums::MessageAction::BoostApply(
            tl::types::MessageActionBoostApply { boosts: 4 },
        ))
        .unwrap();
        assert_eq!((kind, &value["boost_count"]), ("boost_added", &json!(4)));
        let (kind, value) = action_fields(&tl::enums::MessageAction::GiveawayResults(
            tl::types::MessageActionGiveawayResults {
                stars: true,
                winners_count: 2,
                unclaimed_count: 1,
            },
        ))
        .unwrap();
        assert_eq!(kind, "giveaway_completed");
        assert_eq!(value["is_star_giveaway"], true);
    }

    #[test]
    fn giveaway_info_tells_ongoing_from_completed() {
        let ongoing = tl::enums::payments::GiveawayInfo::Info(tl::types::payments::GiveawayInfo {
            participating: true,
            preparing_results: false,
            start_date: 100,
            joined_too_early_date: None,
            admin_disallowed_chat_id: Some(9),
            disallowed_country: None,
        });
        let value = giveaway_info_json(&ongoing);
        assert_eq!(value["is_completed"], false);
        assert_eq!(value["is_participating"], true);
        assert_eq!(value["admin_disallowed_chat_id"], -1_000_000_000_009_i64);
        let done =
            tl::enums::payments::GiveawayInfo::Results(tl::types::payments::GiveawayInfoResults {
                winner: true,
                refunded: false,
                start_date: 100,
                gift_code_slug: Some("code".into()),
                stars_prize: None,
                finish_date: 200,
                winners_count: 3,
                activated_count: Some(1),
            });
        let value = giveaway_info_json(&done);
        assert_eq!(value["is_completed"], true);
        assert_eq!(value["gift_code"], "code");
        assert_eq!(value["actual_winners_selection_date"], 200);
    }
}
