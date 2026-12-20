//! Payments and paid media (past Pyrogram 2.0.106): invoice and paid-media
//! messages, the successful- and refunded-payment service messages, and
//! the pre-checkout, shipping and paid-media purchase updates.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

pub(crate) const MEDIA_KIND_INVOICE: &str = "invoice";
pub(crate) const MEDIA_KIND_PAID_MEDIA: &str = "paid_media";

/// A `messageMediaInvoice` as schema `invoice` (the Bot API's `Invoice`).
pub(crate) fn invoice_json(media: &tl::types::MessageMediaInvoice) -> Value {
    versioned(json!({
        "title": media.title,
        "description": media.description,
        "start_parameter": media.start_param,
        "currency": media.currency,
        "total_amount": media.total_amount,
    }))
}

/// One `MessageExtendedMedia` as schema `paid_media` item (the Bot API's
/// `PaidMedia`): a `preview` before it's bought, else its `photo`,
/// `live_photo` or `video`. `None` for media of another kind.
fn paid_media_item_json(media: &tl::enums::MessageExtendedMedia) -> Option<Value> {
    match media {
        tl::enums::MessageExtendedMedia::Preview(p) => Some(json!({
            "type": "preview",
            "width": p.w,
            "height": p.h,
            "duration": p.video_duration,
        })),
        tl::enums::MessageExtendedMedia::Media(m) => bought_paid_media_json(&m.media),
    }
}

/// Bought paid media as schema `paid_media` item: its `photo`,
/// `live_photo` or `video`. `None` for media of another kind.
pub(crate) fn bought_paid_media_json(media: &tl::enums::MessageMedia) -> Option<Value> {
    match media {
        tl::enums::MessageMedia::Photo(photo) => match media_extras::live_photo_json(photo) {
            Some(live) => Some(json!({"type": "live_photo", "live_photo": live})),
            None => Some(json!({"type": "photo", "photo": photo_media_json(photo)?})),
        },
        tl::enums::MessageMedia::Document(document) => match document_media_json(document)? {
            (MEDIA_KIND_VIDEO, video) => Some(json!({"type": "video", "video": video})),
            _ => None,
        },
        _ => None,
    }
}

/// A `messageMediaPaidMedia` as schema `paid_media` (the Bot API's
/// `PaidMediaInfo`).
pub(crate) fn paid_media_json(media: &tl::types::MessageMediaPaidMedia) -> Value {
    versioned(json!({
        "star_count": media.stars_amount,
        "paid_media": media
            .extended_media
            .iter()
            .filter_map(paid_media_item_json)
            .collect::<Vec<_>>(),
    }))
}

/// An invoice payload as text; bytes that aren't UTF-8 are replaced.
fn payload_text(payload: &[u8]) -> String {
    String::from_utf8_lossy(payload).into_owned()
}

fn shipping_address_json(address: &tl::enums::PostAddress) -> Value {
    let tl::enums::PostAddress::Address(a) = address;
    json!({
        "country_code": a.country_iso2,
        "state": a.state,
        "city": a.city,
        "street_line1": a.street_line1,
        "street_line2": a.street_line2,
        "post_code": a.post_code,
    })
}

fn order_info_json(info: &tl::enums::PaymentRequestedInfo) -> Value {
    let tl::enums::PaymentRequestedInfo::Info(info) = info;
    json!({
        "name": info.name,
        "phone_number": info.phone,
        "email": info.email,
        "shipping_address": info.shipping_address.as_ref().map(shipping_address_json),
    })
}

/// A user confirming a payment, before it's charged, as envelope
/// `pre_checkout_query` (the Bot API's `PreCheckoutQuery`).
pub(crate) fn pre_checkout_query_json(
    update: &tl::types::UpdateBotPrecheckoutQuery,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "pre_checkout_query",
        "pre_checkout_query": {
            "id": update.query_id.to_string(),
            "from_user": user_or_stub(users, update.user_id),
            "currency": update.currency,
            "total_amount": update.total_amount,
            "invoice_payload": payload_text(&update.payload),
            "shipping_option_id": update.shipping_option_id,
            "order_info": update.info.as_ref().map(order_info_json),
        },
    }))
}

/// A user's shipping address for an invoice with a flexible price, as
/// envelope `shipping_query` (the Bot API's `ShippingQuery`).
pub(crate) fn shipping_query_json(
    update: &tl::types::UpdateBotShippingQuery,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "shipping_query",
        "shipping_query": {
            "id": update.query_id.to_string(),
            "from_user": user_or_stub(users, update.user_id),
            "invoice_payload": payload_text(&update.payload),
            "shipping_address": shipping_address_json(&update.shipping_address),
        },
    }))
}

/// A user buying paid media the bot sent with a payload, as envelope
/// `purchased_paid_media` (the Bot API's `PaidMediaPurchased`).
pub(crate) fn purchased_paid_media_json(
    update: &tl::types::UpdateBotPurchasedPaidMedia,
    users: &[tl::enums::User],
) -> Value {
    versioned(json!({
        "type": "purchased_paid_media",
        "purchased_paid_media": {
            "from_user": user_or_stub(users, update.user_id),
            "paid_media_payload": update.payload,
        },
    }))
}

/// The `(service kind, value)` of a payment action.
pub(crate) fn action_fields(action: &tl::enums::MessageAction) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        // The bot's side: everything about the payment.
        A::PaymentSentMe(a) => {
            let tl::enums::PaymentCharge::Charge(charge) = &a.charge;
            (
                "successful_payment",
                json!({
                    "currency": a.currency,
                    "total_amount": a.total_amount,
                    "invoice_payload": payload_text(&a.payload),
                    "subscription_expiration_date": a.subscription_until_date,
                    "is_recurring": a.recurring_init || a.recurring_used,
                    "is_first_recurring": a.recurring_init,
                    "shipping_option_id": a.shipping_option_id,
                    "order_info": a.info.as_ref().map(order_info_json),
                    "telegram_payment_charge_id": charge.id,
                    "provider_payment_charge_id": charge.provider_charge_id,
                }),
            )
        }
        // The payer's side: what was paid, not the bot's details.
        A::PaymentSent(a) => (
            "successful_payment",
            json!({
                "currency": a.currency,
                "total_amount": a.total_amount,
                "subscription_expiration_date": a.subscription_until_date,
                "is_recurring": a.recurring_init || a.recurring_used,
                "is_first_recurring": a.recurring_init,
            }),
        ),
        A::PaymentRefunded(a) => {
            let tl::enums::PaymentCharge::Charge(charge) = &a.charge;
            (
                "refunded_payment",
                json!({
                    "currency": a.currency,
                    "total_amount": a.total_amount,
                    "invoice_payload": a.payload.as_deref().map(payload_text),
                    "telegram_payment_charge_id": charge.id,
                    "provider_payment_charge_id": charge.provider_charge_id,
                }),
            )
        }
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn address() -> tl::enums::PostAddress {
        tl::enums::PostAddress::Address(tl::types::PostAddress {
            street_line1: "1 Main St".into(),
            street_line2: String::new(),
            city: "Springfield".into(),
            state: "IL".into(),
            country_iso2: "US".into(),
            post_code: "62701".into(),
        })
    }

    #[test]
    fn pre_checkout_queries() {
        let update = tl::types::UpdateBotPrecheckoutQuery {
            query_id: 77,
            user_id: 42,
            payload: b"order-1".to_vec(),
            info: Some(tl::enums::PaymentRequestedInfo::Info(
                tl::types::PaymentRequestedInfo {
                    name: Some("Alice".into()),
                    phone: None,
                    email: None,
                    shipping_address: Some(address()),
                },
            )),
            shipping_option_id: Some("fast".into()),
            currency: "USD".into(),
            total_amount: 145,
        };
        let value = pre_checkout_query_json(&update, &[]);
        assert_eq!(value["type"], "pre_checkout_query");
        let query = &value["pre_checkout_query"];
        assert_eq!(query["id"], "77");
        assert_eq!(query["from_user"]["id"], 42);
        assert_eq!(query["invoice_payload"], "order-1");
        assert_eq!(query["shipping_option_id"], "fast");
        assert_eq!(
            (query["currency"].clone(), query["total_amount"].clone()),
            (json!("USD"), json!(145))
        );
        assert_eq!(query["order_info"]["name"], "Alice");
        assert_eq!(
            query["order_info"]["shipping_address"]["city"],
            "Springfield"
        );
    }

    #[test]
    fn shipping_queries() {
        let update = tl::types::UpdateBotShippingQuery {
            query_id: 78,
            user_id: 42,
            payload: b"order-2".to_vec(),
            shipping_address: address(),
        };
        let value = shipping_query_json(&update, &[]);
        assert_eq!(value["type"], "shipping_query");
        let query = &value["shipping_query"];
        assert_eq!(query["id"], "78");
        assert_eq!(query["invoice_payload"], "order-2");
        assert_eq!(query["shipping_address"]["country_code"], "US");
    }

    #[test]
    fn purchased_paid_media() {
        let update = tl::types::UpdateBotPurchasedPaidMedia {
            user_id: 42,
            payload: "pack-1".into(),
            qts: 1,
        };
        let value = purchased_paid_media_json(&update, &[]);
        assert_eq!(value["type"], "purchased_paid_media");
        assert_eq!(value["purchased_paid_media"]["from_user"]["id"], 42);
        assert_eq!(
            value["purchased_paid_media"]["paid_media_payload"],
            "pack-1"
        );
    }
    use crate::convert::tests::{tl_document, tl_photo_media, video_attribute};

    #[test]
    fn invoices() {
        let media = tl::types::MessageMediaInvoice {
            shipping_address_requested: false,
            test: false,
            title: "Cake".into(),
            description: "A cake".into(),
            photo: None,
            receipt_msg_id: None,
            currency: "USD".into(),
            total_amount: 1050,
            start_param: "cake".into(),
            extended_media: None,
        };
        let value = invoice_json(&media);
        assert_eq!(value["title"], "Cake");
        assert_eq!(value["start_parameter"], "cake");
        assert_eq!(value["total_amount"], 1050);
    }

    #[test]
    fn paid_media() {
        let tl::enums::MessageMedia::Document(video) = tl_document(vec![video_attribute()]) else {
            unreachable!()
        };
        let media = tl::types::MessageMediaPaidMedia {
            stars_amount: 25,
            extended_media: vec![
                tl::enums::MessageExtendedMedia::Preview(tl::types::MessageExtendedMediaPreview {
                    w: Some(640),
                    h: Some(480),
                    thumb: None,
                    video_duration: Some(12),
                }),
                tl::enums::MessageExtendedMedia::Media(Box::new(tl::types::MessageExtendedMedia {
                    media: tl::enums::MessageMedia::Photo(tl_photo_media()),
                })),
                tl::enums::MessageExtendedMedia::Media(Box::new(tl::types::MessageExtendedMedia {
                    media: tl::enums::MessageMedia::Document(video),
                })),
                // Neither a photo nor a video: skipped.
                tl::enums::MessageExtendedMedia::Media(Box::new(tl::types::MessageExtendedMedia {
                    media: tl::enums::MessageMedia::Empty,
                })),
            ],
        };
        let value = paid_media_json(&media);
        assert_eq!(value["star_count"], 25);
        let items = value["paid_media"].as_array().unwrap();
        assert_eq!(items.len(), 3);
        assert_eq!(
            items[0],
            json!({"type": "preview", "width": 640, "height": 480, "duration": 12})
        );
        assert_eq!(items[1]["type"], "photo");
        assert!(items[1]["photo"]["file_id"].is_string());
        assert_eq!(items[2]["type"], "video");
        assert_eq!(items[2]["video"]["width"], 1280);
    }

    fn charge() -> tl::enums::PaymentCharge {
        tl::enums::PaymentCharge::Charge(tl::types::PaymentCharge {
            id: "tg".into(),
            provider_charge_id: "prov".into(),
        })
    }

    #[test]
    fn successful_payments() {
        let (kind, value) = action_fields(&tl::enums::MessageAction::PaymentSentMe(
            tl::types::MessageActionPaymentSentMe {
                recurring_init: true,
                recurring_used: false,
                currency: "XTR".into(),
                total_amount: 5,
                payload: b"order-\xff".to_vec(),
                info: Some(tl::enums::PaymentRequestedInfo::Info(
                    tl::types::PaymentRequestedInfo {
                        name: Some("Ann".into()),
                        phone: None,
                        email: None,
                        shipping_address: Some(tl::enums::PostAddress::Address(
                            tl::types::PostAddress {
                                street_line1: "1 Main St".into(),
                                street_line2: String::new(),
                                city: "Town".into(),
                                state: String::new(),
                                country_iso2: "BR".into(),
                                post_code: "123".into(),
                            },
                        )),
                    },
                )),
                shipping_option_id: Some("fast".into()),
                charge: charge(),
                subscription_until_date: Some(100),
            },
        ))
        .unwrap();
        assert_eq!(kind, "successful_payment");
        assert_eq!(value["invoice_payload"], "order-\u{fffd}");
        assert_eq!(value["is_recurring"], true);
        assert_eq!(value["is_first_recurring"], true);
        assert_eq!(value["order_info"]["name"], "Ann");
        assert_eq!(
            value["order_info"]["shipping_address"]["country_code"],
            "BR"
        );
        assert_eq!(value["telegram_payment_charge_id"], "tg");
        assert_eq!(value["provider_payment_charge_id"], "prov");

        let (kind, value) = action_fields(&tl::enums::MessageAction::PaymentSent(
            tl::types::MessageActionPaymentSent {
                recurring_init: false,
                recurring_used: true,
                currency: "USD".into(),
                total_amount: 300,
                invoice_slug: None,
                subscription_until_date: None,
            },
        ))
        .unwrap();
        assert_eq!(kind, "successful_payment");
        assert_eq!(value["is_recurring"], true);
        assert_eq!(value["is_first_recurring"], false);
        assert!(value.get("invoice_payload").is_none());
    }

    #[test]
    fn refunded_payments() {
        let (kind, value) = action_fields(&tl::enums::MessageAction::PaymentRefunded(
            tl::types::MessageActionPaymentRefunded {
                peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }),
                currency: "XTR".into(),
                total_amount: 5,
                payload: Some(b"order".to_vec()),
                charge: charge(),
            },
        ))
        .unwrap();
        assert_eq!(kind, "refunded_payment");
        assert_eq!(value["invoice_payload"], "order");
        assert_eq!(value["telegram_payment_charge_id"], "tg");
    }
}
