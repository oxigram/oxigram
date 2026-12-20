//! Telegram Stars (past Pyrogram 2.0.106): a balance as schema
//! `star_amount`, and a bot's transactions as schema `star_transactions`
//! (the Bot API's `StarTransactions`), their partners told apart as the
//! Bot API server (TDLib) tells them.

use grammers_tl_types as tl;
use serde_json::{Map, Value, json};

use super::gifts::gift_json;
use super::payments::bought_paid_media_json;
use super::*;

/// A Stars amount as schema `star_amount`; `None` for an amount in TON.
pub(crate) fn star_amount_json(amount: &tl::enums::StarsAmount) -> Option<Value> {
    match amount {
        tl::enums::StarsAmount::Amount(a) => Some(json!({
            "amount": a.amount,
            "nanostar_amount": a.nanos,
        })),
        tl::enums::StarsAmount::StarsTonAmount(_) => None,
    }
}

/// A `payments.starsStatus` page of history as schema `star_transactions`:
/// the transactions in Stars (TON ones are left out) and the offset of the
/// next page, `None` on the last.
pub(crate) fn star_transactions_json(status: &tl::enums::payments::StarsStatus) -> Value {
    let tl::enums::payments::StarsStatus::Status(status) = status;
    let transactions: Vec<Value> = status
        .history
        .iter()
        .flatten()
        .filter_map(|tl::enums::StarsTransaction::Transaction(t)| {
            star_transaction_json(t, &status.users, &status.chats)
        })
        .collect();
    versioned(json!({
        "transactions": transactions,
        "next_offset": status.next_offset.as_deref().filter(|offset| !offset.is_empty()),
    }))
}

/// One transaction as schema `star_transaction`: the Stars it moved
/// (always positive), and its `source` when they came in or its `receiver`
/// when they went out.
fn star_transaction_json(
    t: &tl::types::StarsTransaction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<Value> {
    let tl::enums::StarsAmount::Amount(amount) = &t.amount else {
        return None;
    };
    let incoming = amount.amount > 0 || amount.nanos > 0;
    let partner = partner_json(t, incoming, users, chats);
    let mut value = json!({
        "id": t.id,
        "amount": amount.amount.abs(),
        "nanostar_amount": (amount.nanos != 0).then_some(amount.nanos.abs()),
        "date": t.date,
    });
    value[if incoming { "source" } else { "receiver" }] = partner;
    Some(value)
}

fn other() -> Value {
    json!({"type": "other"})
}

/// Who a transaction was with (the Bot API's `TransactionPartner`), from
/// the bot's side. A purchase is Stars the bot spent, or a refund of
/// Stars it got.
fn partner_json(
    t: &tl::types::StarsTransaction,
    incoming: bool,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let purchase = incoming == t.refund;
    match &t.peer {
        tl::enums::StarsTransactionPeer::Fragment => {
            let state = if let Some(date) = t.transaction_date.filter(|&date| date > 0) {
                json!({"type": "succeeded", "date": date, "url": t.transaction_url})
            } else if t.pending {
                json!({"type": "pending"})
            } else if t.failed {
                json!({"type": "failed"})
            } else {
                Value::Null
            };
            json!({"type": "fragment", "withdrawal_state": state})
        }
        tl::enums::StarsTransactionPeer::Ads => json!({"type": "telegram_ads"}),
        tl::enums::StarsTransactionPeer::Api => json!({
            "type": "telegram_api",
            "request_count": t.floodskip_number.unwrap_or(0),
        }),
        tl::enums::StarsTransactionPeer::Peer(p) => {
            peer_partner_json(t, &p.peer, purchase, users, chats)
        }
        _ => other(),
    }
}

/// The partner of a transaction with a user, a bot or a chat.
fn peer_partner_json(
    t: &tl::types::StarsTransaction,
    peer: &tl::enums::Peer,
    purchase: bool,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    // a commission paid by an affiliate program the bot joined
    if t.starref_peer.is_none()
        && let Some(permille) = t.starref_commission_permille.filter(|&p| p > 0 && p < 1000)
    {
        let sponsor = match peer {
            tl::enums::Peer::User(p) => user_or_stub(users, p.user_id),
            _ => Value::Null,
        };
        return json!({
            "type": "affiliate_program",
            "sponsor_user": sponsor,
            "commission_per_mille": permille,
        });
    }
    if t.paid_messages.is_some() || t.posts_search {
        return other();
    }
    let gift = match &t.stargift {
        Some(tl::enums::StarGift::Gift(gift))
            if purchase && !t.stargift_prepaid_upgrade && !t.stargift_auction_bid =>
        {
            Some(gift_json(gift, users, chats))
        }
        Some(_) => return other(),
        None => None,
    };
    let tl::enums::Peer::User(p) = peer else {
        return match gift {
            Some(gift) => json!({
                "type": "chat",
                "chat": raw_peer_chat_json(peer, users, chats),
                "gift": gift,
            }),
            None => other(),
        };
    };
    let mut partner = Map::new();
    partner.insert("type".into(), "user".into());
    partner.insert("user".into(), user_or_stub(users, p.user_id));
    let payload = t
        .bot_payload
        .as_deref()
        .filter(|payload| !payload.is_empty())
        .map(|payload| String::from_utf8_lossy(payload).into_owned());
    let affiliate = || affiliate_json(t, users, chats);
    let has_product = t.title.is_some() || t.description.is_some() || t.photo.is_some();
    let kind = if t.business_transfer {
        if purchase {
            return other();
        }
        "business_account_transfer"
    } else if let Some(gift) = gift {
        partner.insert("gift".into(), gift);
        "gift_purchase"
    } else if let Some(period) = t.subscription_period.filter(|&period| period > 0) {
        if purchase {
            return other();
        }
        partner.insert("subscription_period".into(), period.into());
        partner.insert("invoice_payload".into(), payload.into());
        partner.insert("affiliate".into(), affiliate());
        "invoice_payment"
    } else if t.gift || t.reaction {
        return other();
    } else if let Some(months) = t
        .premium_gift_months
        .filter(|&months| months > 0 && purchase)
    {
        partner.insert("premium_subscription_duration".into(), months.into());
        "premium_purchase"
    } else if purchase {
        return other();
    } else if has_product {
        partner.insert("invoice_payload".into(), payload.into());
        partner.insert("affiliate".into(), affiliate());
        "invoice_payment"
    } else {
        let media: Vec<Value> = t
            .extended_media
            .iter()
            .flatten()
            .filter_map(bought_paid_media_json)
            .collect();
        partner.insert("paid_media".into(), media.into());
        partner.insert("paid_media_payload".into(), payload.into());
        partner.insert("affiliate".into(), affiliate());
        "paid_media_payment"
    };
    partner.insert("transaction_type".into(), kind.into());
    Value::Object(partner)
}

/// The affiliate who got a commission from a sale (the Bot API's
/// `AffiliateInfo`), or `null`.
fn affiliate_json(
    t: &tl::types::StarsTransaction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let (Some(peer), Some(permille), Some(tl::enums::StarsAmount::Amount(amount))) = (
        &t.starref_peer,
        t.starref_commission_permille,
        &t.starref_amount,
    ) else {
        return Value::Null;
    };
    let (user, chat) = match peer {
        tl::enums::Peer::User(p) => (user_or_stub(users, p.user_id), Value::Null),
        peer => (Value::Null, raw_peer_chat_json(peer, users, chats)),
    };
    json!({
        "affiliate_user": user,
        "affiliate_chat": chat,
        "commission_per_mille": permille,
        "amount": amount.amount,
        "nanostar_amount": (amount.nanos != 0).then_some(amount.nanos),
    })
}

/// One `starsSubscription` as schema `star_subscription` (TDLib's
/// `starSubscription`): a channel's invite link or a bot's invoice link.
fn star_subscription_json(
    subscription: &tl::types::StarsSubscription,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::StarsSubscriptionPricing::Pricing(pricing) = &subscription.pricing;
    versioned(json!({
        "id": subscription.id,
        "chat": raw_peer_chat_json(&subscription.peer, users, chats),
        "expiration_date": subscription.until_date,
        "period": pricing.period,
        "star_count": pricing.amount,
        "is_canceled": subscription.canceled,
        "is_canceled_by_bot": subscription.bot_canceled,
        "is_expiring": subscription.missing_balance,
        "can_reuse": subscription.can_refulfill,
        "invite_link": subscription.chat_invite_hash.as_ref().map(|hash| format!("https://t.me/+{hash}")),
        "title": subscription.title,
        "invoice_link": subscription.invoice_slug.as_ref().map(|slug| format!("https://t.me/${slug}")),
    }))
}

/// A `payments.starsStatus` page of the account's subscriptions as schema
/// `star_subscriptions`: the subscriptions and the next page's offset,
/// `None` on the last.
pub(crate) fn star_subscriptions_json(status: &tl::enums::payments::StarsStatus) -> Value {
    let tl::enums::payments::StarsStatus::Status(status) = status;
    let subscriptions: Vec<Value> = status
        .subscriptions
        .iter()
        .flatten()
        .map(|tl::enums::StarsSubscription::Subscription(s)| {
            star_subscription_json(s, &status.users, &status.chats)
        })
        .collect();
    json!({
        "subscriptions": subscriptions,
        "next_offset": status.subscriptions_next_offset.as_ref().filter(|offset| !offset.is_empty()),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stars(amount: i64) -> tl::enums::StarsAmount {
        tl::enums::StarsAmount::Amount(tl::types::StarsAmount { amount, nanos: 0 })
    }

    fn transaction(
        amount: i64,
        peer: tl::enums::StarsTransactionPeer,
    ) -> tl::types::StarsTransaction {
        tl::types::StarsTransaction {
            refund: false,
            pending: false,
            failed: false,
            gift: false,
            reaction: false,
            stargift_upgrade: false,
            business_transfer: false,
            stargift_resale: false,
            posts_search: false,
            stargift_prepaid_upgrade: false,
            stargift_drop_original_details: false,
            phonegroup_message: false,
            stargift_auction_bid: false,
            offer: false,
            id: "charge".into(),
            amount: stars(amount),
            date: 100,
            peer,
            title: None,
            description: None,
            photo: None,
            transaction_date: None,
            transaction_url: None,
            bot_payload: None,
            msg_id: None,
            extended_media: None,
            subscription_period: None,
            giveaway_post_id: None,
            stargift: None,
            floodskip_number: None,
            starref_commission_permille: None,
            starref_peer: None,
            starref_amount: None,
            paid_messages: None,
            premium_gift_months: None,
            ads_proceeds_from_date: None,
            ads_proceeds_to_date: None,
        }
    }

    fn user_peer(user_id: i64) -> tl::enums::StarsTransactionPeer {
        tl::enums::StarsTransactionPeer::Peer(tl::types::StarsTransactionPeer {
            peer: tl::enums::Peer::User(tl::types::PeerUser { user_id }),
        })
    }

    fn json(t: tl::types::StarsTransaction) -> Value {
        star_transaction_json(&t, &[], &[]).expect("a Stars transaction")
    }

    #[test]
    fn an_invoice_sale_and_its_refund() {
        let mut sale = transaction(50, user_peer(42));
        sale.title = Some("Plan".into());
        sale.bot_payload = Some(b"plan-1".to_vec());
        sale.starref_peer = Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }));
        sale.starref_commission_permille = Some(100);
        sale.starref_amount = Some(stars(5));
        let value = json(sale);
        assert_eq!(value["amount"], 50);
        assert!(value["nanostar_amount"].is_null());
        let source = &value["source"];
        assert_eq!(source["type"], "user");
        assert_eq!(source["transaction_type"], "invoice_payment");
        assert_eq!(source["user"]["id"], 42);
        assert_eq!(source["invoice_payload"], "plan-1");
        assert_eq!(source["affiliate"]["affiliate_user"]["id"], 7);
        assert_eq!(source["affiliate"]["commission_per_mille"], 100);
        assert_eq!(source["affiliate"]["amount"], 5);

        let mut refund = transaction(-50, user_peer(42));
        refund.refund = true;
        refund.title = Some("Plan".into());
        let value = json(refund);
        assert_eq!(value["amount"], 50);
        assert!(value.get("source").is_none());
        assert_eq!(value["receiver"]["transaction_type"], "invoice_payment");
    }

    #[test]
    fn paid_media_and_subscription_sales() {
        let mut media = transaction(10, user_peer(42));
        media.bot_payload = Some(b"pm".to_vec());
        media.extended_media = Some(Vec::new());
        let source = &json(media)["source"];
        assert_eq!(source["transaction_type"], "paid_media_payment");
        assert_eq!(source["paid_media_payload"], "pm");
        assert_eq!(source["paid_media"], json!([]));

        let mut subscription = transaction(100, user_peer(42));
        subscription.subscription_period = Some(2592000);
        subscription.title = Some("Club".into());
        let source = &json(subscription)["source"];
        assert_eq!(source["transaction_type"], "invoice_payment");
        assert_eq!(source["subscription_period"], 2592000);
    }

    #[test]
    fn spending_partners() {
        let mut premium = transaction(-1000, user_peer(42));
        premium.premium_gift_months = Some(3);
        let receiver = &json(premium)["receiver"];
        assert_eq!(receiver["transaction_type"], "premium_purchase");
        assert_eq!(receiver["premium_subscription_duration"], 3);

        let mut api = transaction(-3, tl::enums::StarsTransactionPeer::Api);
        api.floodskip_number = Some(30);
        assert_eq!(
            json(api)["receiver"],
            json!({"type": "telegram_api", "request_count": 30})
        );

        let ads = transaction(-3, tl::enums::StarsTransactionPeer::Ads);
        assert_eq!(json(ads)["receiver"], json!({"type": "telegram_ads"}));

        let mut withdrawal = transaction(-500, tl::enums::StarsTransactionPeer::Fragment);
        withdrawal.transaction_date = Some(200);
        withdrawal.transaction_url = Some("https://fragment.com/tx".into());
        assert_eq!(
            json(withdrawal)["receiver"]["withdrawal_state"],
            json!({"type": "succeeded", "date": 200, "url": "https://fragment.com/tx"})
        );

        let store = transaction(5, tl::enums::StarsTransactionPeer::AppStore);
        assert_eq!(json(store)["source"], json!({"type": "other"}));
    }

    #[test]
    fn affiliate_program_commissions() {
        let mut commission = transaction(5, user_peer(9));
        commission.starref_commission_permille = Some(200);
        assert_eq!(
            json(commission)["source"],
            json!({
                "type": "affiliate_program",
                "sponsor_user": {"v": 1, "id": 9},
                "commission_per_mille": 200,
            })
        );
    }

    #[test]
    fn ton_transactions_are_left_out_and_offsets_end() {
        let mut ton = transaction(0, user_peer(1));
        ton.amount =
            tl::enums::StarsAmount::StarsTonAmount(tl::types::StarsTonAmount { amount: 5 });
        let status = tl::enums::payments::StarsStatus::Status(tl::types::payments::StarsStatus {
            balance: stars(10),
            subscriptions: None,
            subscriptions_next_offset: None,
            subscriptions_missing_balance: None,
            history: Some(vec![
                tl::enums::StarsTransaction::Transaction(ton),
                tl::enums::StarsTransaction::Transaction(transaction(-1, user_peer(1))),
            ]),
            next_offset: Some(String::new()),
            chats: Vec::new(),
            users: Vec::new(),
        });
        let value = star_transactions_json(&status);
        assert_eq!(value["transactions"].as_array().unwrap().len(), 1);
        assert!(value["next_offset"].is_null());
        assert_eq!(
            star_amount_json(&stars(10)),
            Some(json!({"amount": 10, "nanostar_amount": 0}))
        );
    }

    #[test]
    fn star_subscriptions_link_their_chat_or_invoice() {
        let status = tl::enums::payments::StarsStatus::Status(tl::types::payments::StarsStatus {
            balance: tl::enums::StarsAmount::Amount(tl::types::StarsAmount {
                amount: 0,
                nanos: 0,
            }),
            subscriptions: Some(vec![tl::enums::StarsSubscription::Subscription(
                tl::types::StarsSubscription {
                    canceled: false,
                    can_refulfill: true,
                    missing_balance: true,
                    bot_canceled: false,
                    id: "sub1".into(),
                    peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 9 }),
                    until_date: 2000,
                    pricing: tl::enums::StarsSubscriptionPricing::Pricing(
                        tl::types::StarsSubscriptionPricing {
                            period: 2592000,
                            amount: 50,
                        },
                    ),
                    chat_invite_hash: Some("abc".into()),
                    title: None,
                    photo: None,
                    invoice_slug: None,
                },
            )]),
            subscriptions_next_offset: Some("next".into()),
            subscriptions_missing_balance: None,
            history: None,
            next_offset: None,
            chats: vec![],
            users: vec![],
        });
        let value = star_subscriptions_json(&status);
        let sub = &value["subscriptions"][0];
        assert_eq!(sub["id"], "sub1");
        assert_eq!(sub["chat"]["id"], -1_000_000_000_009_i64);
        assert_eq!(sub["star_count"], 50);
        assert_eq!(sub["is_expiring"], true);
        assert_eq!(sub["invite_link"], "https://t.me/+abc");
        assert!(sub["invoice_link"].is_null());
        assert_eq!(value["next_offset"], "next");
    }
}
