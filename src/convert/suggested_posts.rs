//! Suggested posts and channel direct messages (past Pyrogram 2.0.106): a
//! message's suggested-post info and direct-messages topic, and the
//! suggested-post approval, payment and refund service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// A `StarsAmount` as schema `suggested_post_price`: Telegram Stars
/// (`XTR`) or nanograms of TON.
fn price_json(price: &tl::enums::StarsAmount) -> Value {
    match price {
        tl::enums::StarsAmount::Amount(stars) => json!({"currency": "XTR", "amount": stars.amount}),
        tl::enums::StarsAmount::StarsTonAmount(ton) => {
            json!({"currency": "TON", "amount": ton.amount})
        }
    }
}

/// A message's `suggestedPost` as schema `suggested_post_info`.
pub(crate) fn suggested_post_info_json(post: &tl::enums::SuggestedPost) -> Value {
    let tl::enums::SuggestedPost::Post(post) = post;
    let state = if post.accepted {
        "approved"
    } else if post.rejected {
        "declined"
    } else {
        "pending"
    };
    json!({
        "state": state,
        "price": post.price.as_ref().map(price_json),
        "send_date": post.schedule_date,
    })
}

/// A message's topic in a channel's direct messages chat, as schema
/// `direct_messages_topic`: the user the topic is with, whose id is the
/// topic's. `null` outside such chats.
pub(crate) fn direct_messages_topic_json(
    peer: &tl::enums::Peer,
    saved_peer: Option<&tl::enums::Peer>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::Peer::Channel(channel) = peer else {
        return Value::Null;
    };
    let monoforum = matches!(
        find_chat(chats, channel.channel_id),
        Some(tl::enums::Chat::Channel(c)) if c.monoforum
    );
    match saved_peer {
        Some(tl::enums::Peer::User(p)) if monoforum => json!({
            "topic_id": p.user_id,
            "user": user_or_stub(users, p.user_id),
        }),
        _ => Value::Null,
    }
}

/// The `(service kind, value)` of a suggested-post action.
pub(crate) fn action_fields(action: &tl::enums::MessageAction) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        A::SuggestedPostApproval(a) if a.rejected => (
            "suggested_post_declined",
            json!({"comment": a.reject_comment}),
        ),
        // approved, but the payer couldn't pay
        A::SuggestedPostApproval(a) if a.balance_too_low => (
            "suggested_post_approval_failed",
            json!({"price": a.price.as_ref().map(price_json)}),
        ),
        A::SuggestedPostApproval(a) => (
            "suggested_post_approved",
            json!({
                "price": a.price.as_ref().map(price_json),
                "send_date": a.schedule_date,
            }),
        ),
        A::SuggestedPostSuccess(a) => (
            "suggested_post_paid",
            match &a.price {
                tl::enums::StarsAmount::Amount(stars) => json!({
                    "currency": "XTR",
                    "star_amount": {"amount": stars.amount, "nanostar_amount": stars.nanos},
                }),
                tl::enums::StarsAmount::StarsTonAmount(ton) => {
                    json!({"currency": "TON", "amount": ton.amount})
                }
            },
        ),
        A::SuggestedPostRefund(a) => (
            "suggested_post_refunded",
            json!({
                "reason": if a.payer_initiated { "payment_refunded" } else { "post_deleted" },
            }),
        ),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stars(amount: i64) -> tl::enums::StarsAmount {
        tl::enums::StarsAmount::Amount(tl::types::StarsAmount { amount, nanos: 0 })
    }

    fn ton(amount: i64) -> tl::enums::StarsAmount {
        tl::enums::StarsAmount::StarsTonAmount(tl::types::StarsTonAmount { amount })
    }

    #[test]
    fn suggested_post_info() {
        let info = |accepted, rejected, price| {
            suggested_post_info_json(&tl::enums::SuggestedPost::Post(tl::types::SuggestedPost {
                accepted,
                rejected,
                price,
                schedule_date: Some(100),
            }))
        };
        let value = info(false, false, Some(stars(50)));
        assert_eq!(value["state"], "pending");
        assert_eq!(value["price"], json!({"currency": "XTR", "amount": 50}));
        assert_eq!(value["send_date"], 100);
        assert_eq!(info(true, false, None)["state"], "approved");
        assert_eq!(info(false, true, None)["price"], Value::Null);
        assert_eq!(info(false, true, Some(ton(7)))["state"], "declined");
    }

    #[test]
    fn direct_messages_topics() {
        let peer = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 9 });
        let saved = tl::enums::Peer::User(tl::types::PeerUser { user_id: 4 });
        let mut channel = crate::convert::tests::tl_channel(9, "News DMs", true);
        // not a monoforum: no topic
        let chats = vec![channel.clone()];
        assert_eq!(
            direct_messages_topic_json(&peer, Some(&saved), &[], &chats),
            Value::Null
        );
        if let tl::enums::Chat::Channel(c) = &mut channel {
            c.monoforum = true;
        }
        let chats = vec![channel];
        let value = direct_messages_topic_json(&peer, Some(&saved), &[], &chats);
        assert_eq!(value["topic_id"], 4);
        assert_eq!(value["user"]["id"], 4);
        assert_eq!(
            direct_messages_topic_json(&peer, None, &[], &chats),
            Value::Null
        );
    }

    #[test]
    fn suggested_post_services() {
        use tl::enums::MessageAction as A;
        let approval = |rejected, balance_too_low| {
            A::SuggestedPostApproval(tl::types::MessageActionSuggestedPostApproval {
                rejected,
                balance_too_low,
                reject_comment: rejected.then(|| "no".into()),
                schedule_date: Some(200),
                price: Some(ton(1_000_000_000)),
            })
        };
        let (kind, value) = action_fields(&approval(false, false)).unwrap();
        assert_eq!(kind, "suggested_post_approved");
        assert_eq!(value["price"]["currency"], "TON");
        assert_eq!(value["send_date"], 200);
        let (kind, value) = action_fields(&approval(false, true)).unwrap();
        assert_eq!(kind, "suggested_post_approval_failed");
        assert_eq!(value["price"]["amount"], 1_000_000_000);
        let (kind, value) = action_fields(&approval(true, false)).unwrap();
        assert_eq!(kind, "suggested_post_declined");
        assert_eq!(value["comment"], "no");

        let (kind, value) = action_fields(&A::SuggestedPostSuccess(
            tl::types::MessageActionSuggestedPostSuccess { price: stars(40) },
        ))
        .unwrap();
        assert_eq!(kind, "suggested_post_paid");
        assert_eq!(value["currency"], "XTR");
        assert_eq!(value["star_amount"]["amount"], 40);
        let (_, value) = action_fields(&A::SuggestedPostSuccess(
            tl::types::MessageActionSuggestedPostSuccess { price: ton(5) },
        ))
        .unwrap();
        assert_eq!(value, json!({"currency": "TON", "amount": 5}));

        let (kind, value) = action_fields(&A::SuggestedPostRefund(
            tl::types::MessageActionSuggestedPostRefund {
                payer_initiated: true,
            },
        ))
        .unwrap();
        assert_eq!(kind, "suggested_post_refunded");
        assert_eq!(value["reason"], "payment_refunded");
    }
}
