//! Gifts past Pyrogram 2.0.106: the gift an `owned_gift_id` names, the
//! filters of a saved-gifts page, payments made in Telegram Stars through
//! a payment form, and the business account a connection belongs to.

use grammers_session::types::PeerRef;
use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::{CoreResult, err_payload, flag};
use crate::client::context::Ctx;

impl Ctx {
    /// The ref of the business account a bot's connection belongs to
    /// (`account.getBotBusinessConnection`, whose reply also caches it).
    pub(crate) async fn business_owner(&self, connection_id: &str) -> CoreResult<PeerRef> {
        let updates = self
            .invoke(&tl::functions::account::GetBotBusinessConnection {
                connection_id: connection_id.to_string(),
            })
            .await?;
        self.ingest_updates(&updates).await;
        let user_id = connection_user_id(&updates)
            .ok_or_else(|| err_payload("other", "the reply carried no business connection"))?;
        self.peer_ref(user_id).await
    }

    /// Pay an invoice in Telegram Stars: fetch its payment form
    /// (`payments.getPaymentForm` with `form`), then pay it
    /// (`payments.sendStarsForm` with `send`, which may carry what the form
    /// request mustn't, such as a gift's text). `price_limit` refuses a
    /// form asking for more Stars than that; both requests go through the
    /// `business` connection when one is given.
    pub(crate) async fn pay_with_stars(
        &self,
        business: Option<&str>,
        form: tl::enums::InputInvoice,
        send: tl::enums::InputInvoice,
        price_limit: Option<i64>,
    ) -> CoreResult<tl::enums::Updates> {
        let form = self
            .invoke_as(
                business,
                tl::functions::payments::GetPaymentForm {
                    invoice: form,
                    theme_params: None,
                },
            )
            .await?;
        let (form_id, invoice) = match form {
            tl::enums::payments::PaymentForm::Stars(f) => (f.form_id, f.invoice),
            tl::enums::payments::PaymentForm::StarGift(f) => (f.form_id, f.invoice),
            tl::enums::payments::PaymentForm::Form(_) => {
                return Err(err_payload(
                    "other",
                    "the invoice isn't paid in Telegram Stars",
                ));
            }
        };
        if let Some(limit) = price_limit {
            let tl::enums::Invoice::Invoice(invoice) = &invoice;
            let price: i64 = invoice
                .prices
                .iter()
                .map(|tl::enums::LabeledPrice::Price(p)| p.amount)
                .sum();
            if price > limit {
                return Err(err_payload(
                    "value",
                    format!("the price is {price} Telegram Stars, more than the {limit} given"),
                ));
            }
        }
        let result = self
            .invoke_as(
                business,
                tl::functions::payments::SendStarsForm {
                    form_id,
                    invoice: send,
                },
            )
            .await?;
        match result {
            tl::enums::payments::PaymentResult::Result(paid) => {
                self.ingest_updates(&paid.updates).await;
                Ok(paid.updates)
            }
            tl::enums::payments::PaymentResult::PaymentVerificationNeeded(_) => Err(err_payload(
                "other",
                "Telegram asked to verify the payment in a browser",
            )),
        }
    }
}

/// The user id of the connection a `getBotBusinessConnection` reply holds.
fn connection_user_id(updates: &tl::enums::Updates) -> Option<i64> {
    let user_of = |update: &tl::enums::Update| match update {
        tl::enums::Update::BotBusinessConnect(update) => {
            let tl::enums::BotBusinessConnection::Connection(c) = &update.connection;
            Some(c.user_id)
        }
        _ => None,
    };
    match updates {
        tl::enums::Updates::Updates(u) => u.updates.iter().find_map(user_of),
        tl::enums::Updates::Combined(u) => u.updates.iter().find_map(user_of),
        tl::enums::Updates::UpdateShort(u) => user_of(&u.update),
        _ => None,
    }
}

/// A text with its entities, `None` when it is empty (gift texts).
pub(crate) fn text_with_entities(
    text: Option<String>,
    entities: Option<Vec<tl::enums::MessageEntity>>,
) -> Option<tl::enums::TextWithEntities> {
    let text = text.filter(|text| !text.is_empty())?;
    Some(tl::enums::TextWithEntities::Entities(
        tl::types::TextWithEntities {
            text,
            entities: entities.unwrap_or_default(),
        },
    ))
}

/// The filters of a page of owned gifts, with the Bot API's names
/// (`getUserGifts`, `getChatGifts`, `getBusinessAccountGifts`).
#[derive(Deserialize, Default)]
pub(crate) struct GiftFilters {
    #[serde(default, deserialize_with = "flag")]
    exclude_unsaved: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_saved: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_unlimited: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_limited_upgradable: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_limited_non_upgradable: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_unique: bool,
    #[serde(default, deserialize_with = "flag")]
    exclude_from_blockchain: bool,
    #[serde(default, deserialize_with = "flag")]
    sort_by_price: bool,
}

impl GiftFilters {
    /// The `payments.getSavedStarGifts` request for a page of `peer`'s
    /// gifts.
    pub(crate) fn request(
        &self,
        peer: tl::enums::InputPeer,
        offset: String,
        limit: i32,
    ) -> tl::functions::payments::GetSavedStarGifts {
        tl::functions::payments::GetSavedStarGifts {
            exclude_unsaved: self.exclude_unsaved,
            exclude_saved: self.exclude_saved,
            exclude_unlimited: self.exclude_unlimited,
            exclude_unique: self.exclude_unique,
            sort_by_value: self.sort_by_price,
            exclude_upgradable: self.exclude_limited_upgradable,
            exclude_unupgradable: self.exclude_limited_non_upgradable,
            peer_color_available: false,
            exclude_hosted: self.exclude_from_blockchain,
            peer,
            collection_id: None,
            offset,
            limit,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_gift_texts_are_left_out() {
        assert!(text_with_entities(None, None).is_none());
        assert!(text_with_entities(Some(String::new()), None).is_none());
        let Some(tl::enums::TextWithEntities::Entities(text)) =
            text_with_entities(Some("hi".into()), None)
        else {
            panic!("no text");
        };
        assert_eq!(text.text, "hi");
        assert!(text.entities.is_empty());
    }

    #[test]
    fn filters_map_onto_the_saved_gifts_request() {
        let filters: GiftFilters = serde_json::from_value(serde_json::json!({
            "exclude_unsaved": true,
            "exclude_limited_non_upgradable": true,
            "exclude_from_blockchain": true,
            "sort_by_price": true,
        }))
        .unwrap();
        let request = filters.request(tl::enums::InputPeer::PeerSelf, "o".into(), 7);
        assert!(request.exclude_unsaved && request.exclude_unupgradable);
        assert!(request.exclude_hosted && request.sort_by_value);
        assert!(!request.exclude_saved && !request.exclude_upgradable);
        assert_eq!((request.offset.as_str(), request.limit), ("o", 7));
    }
}
