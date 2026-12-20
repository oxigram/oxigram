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

    /// The gift an `owned_gift_id` names, as TDLib and the Bot API spell
    /// it: `<chat id>_<saved id>` for a chat's gift, `@<name>` for a unique
    /// gift by name, else the id of the gift's message.
    pub(crate) async fn input_saved_gift(
        &self,
        owned_gift_id: &str,
    ) -> CoreResult<tl::enums::InputSavedStarGift> {
        match parse_owned_gift_id(owned_gift_id)? {
            OwnedGiftId::Message(msg_id) => Ok(tl::enums::InputSavedStarGift::User(
                tl::types::InputSavedStarGiftUser { msg_id },
            )),
            OwnedGiftId::Chat(chat_id, saved_id) => Ok(tl::enums::InputSavedStarGift::Chat(
                tl::types::InputSavedStarGiftChat {
                    peer: self.peer_ref(chat_id).await?.into(),
                    saved_id,
                },
            )),
            OwnedGiftId::Slug(slug) => Ok(tl::enums::InputSavedStarGift::Slug(
                tl::types::InputSavedStarGiftSlug { slug },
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

/// What an `owned_gift_id` names.
#[derive(Debug, PartialEq)]
enum OwnedGiftId {
    Message(i32),
    Chat(i64, i64),
    Slug(String),
}

fn parse_owned_gift_id(id: &str) -> CoreResult<OwnedGiftId> {
    let invalid = || err_payload("value", format!("{id:?} is not an owned gift id"));
    if let Some(slug) = id.strip_prefix('@') {
        return Ok(OwnedGiftId::Slug(slug.to_string()));
    }
    match id.split_once('_') {
        Some((chat, saved)) => Ok(OwnedGiftId::Chat(
            chat.parse().map_err(|_| invalid())?,
            saved.parse().map_err(|_| invalid())?,
        )),
        None => id.parse().map(OwnedGiftId::Message).map_err(|_| invalid()),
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

/// The gifts a business account accepts (the Bot API's
/// `AcceptedGiftTypes`).
#[derive(Deserialize)]
pub(crate) struct AcceptedGiftTypesArg {
    #[serde(default, deserialize_with = "flag")]
    unlimited_gifts: bool,
    #[serde(default, deserialize_with = "flag")]
    limited_gifts: bool,
    #[serde(default, deserialize_with = "flag")]
    unique_gifts: bool,
    #[serde(default, deserialize_with = "flag")]
    premium_subscription: bool,
    #[serde(default, deserialize_with = "flag")]
    gifts_from_channels: bool,
}

impl AcceptedGiftTypesArg {
    /// The privacy settings TDLib sends for a business account's gift
    /// settings: the gift button and the gifts it refuses (none when it
    /// accepts every kind).
    /// `current` with its gift settings replaced; every other flag of the
    /// account's global privacy settings is kept, since the server takes
    /// the whole object.
    pub(crate) fn privacy_settings(
        &self,
        current: tl::enums::GlobalPrivacySettings,
        show_gift_button: bool,
    ) -> tl::enums::GlobalPrivacySettings {
        let tl::enums::GlobalPrivacySettings::Settings(current) = current;
        let disallowed = tl::types::DisallowedGiftsSettings {
            disallow_unlimited_stargifts: !self.unlimited_gifts,
            disallow_limited_stargifts: !self.limited_gifts,
            disallow_unique_stargifts: !self.unique_gifts,
            disallow_premium_gifts: !self.premium_subscription,
            disallow_stargifts_from_channels: !self.gifts_from_channels,
        };
        let refuses_some = disallowed.disallow_unlimited_stargifts
            || disallowed.disallow_limited_stargifts
            || disallowed.disallow_unique_stargifts
            || disallowed.disallow_premium_gifts
            || disallowed.disallow_stargifts_from_channels;
        tl::enums::GlobalPrivacySettings::Settings(tl::types::GlobalPrivacySettings {
            display_gifts_button: show_gift_button,
            disallowed_gifts: refuses_some
                .then_some(tl::enums::DisallowedGiftsSettings::Settings(disallowed)),
            ..current
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn owned_gift_ids_name_a_message_a_chat_gift_or_a_slug() {
        assert_eq!(parse_owned_gift_id("42"), Ok(OwnedGiftId::Message(42)));
        assert_eq!(
            parse_owned_gift_id("-1000000000009_5"),
            Ok(OwnedGiftId::Chat(-1_000_000_000_009, 5))
        );
        assert_eq!(
            parse_owned_gift_id("@CoolCat-7"),
            Ok(OwnedGiftId::Slug("CoolCat-7".into()))
        );
        assert!(parse_owned_gift_id("x").is_err());
        assert!(parse_owned_gift_id("1_x").is_err());
    }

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
    fn accepted_gift_types_become_the_gifts_refused() {
        let all: AcceptedGiftTypesArg = serde_json::from_value(serde_json::json!({
            "unlimited_gifts": true,
            "limited_gifts": true,
            "unique_gifts": true,
            "premium_subscription": true,
            "gifts_from_channels": true,
        }))
        .unwrap();
        let current =
            tl::enums::GlobalPrivacySettings::Settings(tl::types::GlobalPrivacySettings {
                archive_and_mute_new_noncontact_peers: true,
                keep_archived_unmuted: false,
                keep_archived_folders: false,
                hide_read_marks: true,
                new_noncontact_peers_require_premium: false,
                display_gifts_button: false,
                noncontact_peers_paid_stars: Some(10),
                disallowed_gifts: None,
            });
        let tl::enums::GlobalPrivacySettings::Settings(settings) =
            all.privacy_settings(current.clone(), true);
        assert!(settings.display_gifts_button);
        // the account's other settings survive
        assert!(settings.archive_and_mute_new_noncontact_peers && settings.hide_read_marks);
        assert_eq!(settings.noncontact_peers_paid_stars, Some(10));
        assert!(settings.disallowed_gifts.is_none());

        let some: AcceptedGiftTypesArg =
            serde_json::from_value(serde_json::json!({"unique_gifts": true})).unwrap();
        let tl::enums::GlobalPrivacySettings::Settings(settings) =
            some.privacy_settings(current, false);
        let Some(tl::enums::DisallowedGiftsSettings::Settings(refused)) = settings.disallowed_gifts
        else {
            panic!("nothing refused");
        };
        assert!(refused.disallow_unlimited_stargifts && refused.disallow_premium_gifts);
        assert!(!refused.disallow_unique_stargifts);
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
