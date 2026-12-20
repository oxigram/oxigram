//! Gifts (past Pyrogram 2.0.106): regular and unique gifts, and the gift,
//! unique-gift and gift-upgrade-sent service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// The service-notifications account, whose gift messages aren't the
/// receiver's own.
const SERVICE_NOTIFICATIONS_ID: i64 = 777000;

fn publisher_chat(
    released_by: Option<&tl::enums::Peer>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    released_by.map_or(Value::Null, |peer| raw_peer_chat_json(peer, users, chats))
}

fn positive<T: Default + PartialOrd>(value: Option<T>) -> Option<T> {
    value.filter(|v| *v > T::default())
}

/// A regular `starGift` as schema `gift` (the Bot API's `Gift`).
pub(crate) fn gift_json(
    gift: &tl::types::StarGift,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let limited = positive(gift.availability_total).is_some();
    let personal = positive(gift.per_user_total).is_some();
    versioned(json!({
        "id": gift.id.to_string(),
        "sticker": custom_emoji_sticker_json(&gift.sticker),
        "star_count": gift.stars,
        "upgrade_star_count": positive(gift.upgrade_stars),
        "is_premium": gift.require_premium,
        "has_colors": gift.peer_color_available,
        "total_count": limited.then_some(gift.availability_total),
        "remaining_count": limited.then_some(gift.availability_remains.unwrap_or(0)),
        "personal_total_count": personal.then_some(gift.per_user_total),
        "personal_remaining_count": personal.then_some(gift.per_user_remains.unwrap_or(0)),
        "background": gift.background.as_ref().map(|background| {
            let tl::enums::StarGiftBackground::Background(b) = background;
            json!({
                "center_color": b.center_color,
                "edge_color": b.edge_color,
                "text_color": b.text_color,
            })
        }),
        "unique_gift_variant_count": positive(gift.upgrade_variants),
        "publisher_chat": publisher_chat(gift.released_by.as_ref(), users, chats),
    }))
}

/// A unique attribute's rarity as `(rarity_per_mille, rarity)`: crafted
/// models have a named rarity and a per-mille rate of 0.
fn rarity(rarity: &tl::enums::StarGiftAttributeRarity) -> (i32, Option<&'static str>) {
    use tl::enums::StarGiftAttributeRarity as R;
    match rarity {
        R::Rarity(r) => (r.permille, None),
        R::Uncommon => (0, Some("uncommon")),
        R::Rare => (0, Some("rare")),
        R::Epic => (0, Some("epic")),
        R::Legendary => (0, Some("legendary")),
    }
}

/// A collectible peer color as schema `colors` (the Bot API's
/// `UniqueGiftColors`); dark themes fall back to the light colors.
pub(crate) fn unique_gift_colors_json(color: &tl::types::PeerColorCollectible) -> Value {
    let dark_colors = color
        .dark_colors
        .as_ref()
        .filter(|colors| !colors.is_empty())
        .unwrap_or(&color.colors);
    json!({
        "model_custom_emoji_id": color.gift_emoji_id.to_string(),
        "symbol_custom_emoji_id": color.background_emoji_id.to_string(),
        "light_theme_main_color": color.accent_color,
        "light_theme_other_colors": color.colors,
        "dark_theme_main_color": color.dark_accent_color.unwrap_or(color.accent_color),
        "dark_theme_other_colors": dark_colors,
    })
}

/// A `starGiftUnique` as schema `unique_gift` (the Bot API's `UniqueGift`),
/// its model, symbol and backdrop from the gift's attributes.
pub(crate) fn unique_gift_json(
    gift: &tl::types::StarGiftUnique,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let (mut model, mut symbol, mut backdrop) = (Value::Null, Value::Null, Value::Null);
    for attribute in &gift.attributes {
        match attribute {
            tl::enums::StarGiftAttribute::Model(a) => {
                let (per_mille, named) = rarity(&a.rarity);
                model = json!({
                    "name": a.name,
                    "sticker": custom_emoji_sticker_json(&a.document),
                    "rarity_per_mille": per_mille,
                    "rarity": named,
                });
            }
            tl::enums::StarGiftAttribute::Pattern(a) => {
                symbol = json!({
                    "name": a.name,
                    "sticker": custom_emoji_sticker_json(&a.document),
                    "rarity_per_mille": rarity(&a.rarity).0,
                });
            }
            tl::enums::StarGiftAttribute::Backdrop(a) => {
                backdrop = json!({
                    "name": a.name,
                    "colors": {
                        "center_color": a.center_color,
                        "edge_color": a.edge_color,
                        "symbol_color": a.pattern_color,
                        "text_color": a.text_color,
                    },
                    "rarity_per_mille": rarity(&a.rarity).0,
                });
            }
            tl::enums::StarGiftAttribute::OriginalDetails(_) => {}
        }
    }
    versioned(json!({
        "gift_id": gift.gift_id.to_string(),
        "base_name": gift.title,
        "name": gift.slug,
        "number": gift.num,
        "model": model,
        "symbol": symbol,
        "backdrop": backdrop,
        "is_premium": gift.require_premium,
        "is_burned": gift.burned,
        "is_from_blockchain": gift.host_id.is_some(),
        "colors": match &gift.peer_color {
            Some(tl::enums::PeerColor::Collectible(color)) => unique_gift_colors_json(color),
            _ => Value::Null,
        },
        "publisher_chat": publisher_chat(gift.released_by.as_ref(), users, chats),
    }))
}

/// A gift message's text and entities, when it has any text.
fn insert_text(
    map: &mut serde_json::Map<String, Value>,
    text: Option<&tl::enums::TextWithEntities>,
) {
    let Some(tl::enums::TextWithEntities::Entities(text)) = text else {
        return;
    };
    if text.text.is_empty() {
        return;
    }
    map.insert("text".into(), json!(text.text));
    if !text.entities.is_empty() {
        map.insert("entities".into(), entities_value(Some(&text.entities)));
    }
}

/// The private chat a service message is in, unless it's the service
/// notifications account's.
fn private_chat_user(m: &tl::types::MessageService) -> Option<i64> {
    match &m.peer_id {
        tl::enums::Peer::User(p) if p.user_id != SERVICE_NOTIFICATIONS_ID => Some(p.user_id),
        _ => None,
    }
}

/// A received gift's id, as TDLib and the Bot API spell it: the owner
/// chat's id and the gift's saved id for gifts a chat owns, else the gift
/// message's id.
fn owned_gift_id(peer: Option<&tl::enums::Peer>, saved_id: Option<i64>) -> Option<String> {
    Some(format!("{}_{}", raw_peer_marked_id(peer?), saved_id?))
}

/// The `(kind, GiftInfo)` of a `messageActionStarGift`: `gift`, or
/// `gift_upgrade_sent` for an upgrade paid for after the gift was sent.
fn gift_info(
    m: &tl::types::MessageService,
    a: &tl::types::MessageActionStarGift,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    let tl::enums::StarGift::Gift(gift) = &a.gift else {
        return None;
    };
    let owned_id = if a.auction_acquired {
        None
    } else if a.peer.is_some() && !a.prepaid_upgrade {
        owned_gift_id(a.peer.as_ref(), a.saved_id)
    } else if !m.out && private_chat_user(m).is_some() {
        Some(a.gift_msg_id.unwrap_or(m.id).to_string())
    } else {
        None
    };
    let mut map = serde_json::Map::new();
    map.insert("gift".into(), gift_json(gift, users, chats));
    map.insert("owned_gift_id".into(), json!(owned_id));
    map.insert(
        "convert_star_count".into(),
        json!(positive(a.convert_stars)),
    );
    map.insert(
        "prepaid_upgrade_star_count".into(),
        json!(positive(a.upgrade_stars)),
    );
    map.insert("is_upgrade_separate".into(), json!(a.upgrade_separate));
    map.insert("can_be_upgraded".into(), json!(a.can_upgrade));
    insert_text(&mut map, a.message.as_ref());
    map.insert("is_private".into(), json!(a.name_hidden));
    map.insert("unique_gift_number".into(), json!(positive(a.gift_num)));
    let kind = if a.prepaid_upgrade {
        "gift_upgrade_sent"
    } else {
        "gift"
    };
    Some((kind, Value::Object(map)))
}

/// A unique gift's origin, and for a resale its price as `(currency,
/// amount)`, in TDLib's order of precedence.
fn unique_gift_origin(
    a: &tl::types::MessageActionStarGiftUnique,
) -> (&'static str, Option<(&'static str, i64)>) {
    let price = a.resale_amount.as_ref().map(|amount| match amount {
        tl::enums::StarsAmount::Amount(stars) => ("XTR", stars.amount),
        tl::enums::StarsAmount::StarsTonAmount(ton) => ("TON", ton.amount),
    });
    if a.craft {
        ("craft", None)
    } else if a.assigned {
        match price {
            Some(("TON", amount)) if amount != 0 && a.from_offer => ("offer", None),
            Some(("TON", amount)) if amount != 0 => ("resale", price),
            _ => ("blockchain", None),
        }
    } else if a.from_offer {
        ("offer", None)
    } else if a.prepaid_upgrade {
        ("gifted_upgrade", None)
    } else if price.is_some() {
        ("resale", price)
    } else if a.upgrade {
        ("upgrade", None)
    } else {
        ("transfer", None)
    }
}

/// The `(kind, value)` of a `messageActionStarGiftUnique`: `unique_gift`
/// (`UniqueGiftInfo`), or for a refunded one `gift` (`GiftInfo`) holding the
/// regular gift it came from, as the Bot API reports it.
fn unique_gift_info(
    m: &tl::types::MessageService,
    a: &tl::types::MessageActionStarGiftUnique,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    let gift = match (&a.gift, a.refunded) {
        (tl::enums::StarGift::Gift(gift), true) => {
            return Some(("gift", json!({"gift": gift_json(gift, users, chats)})));
        }
        (tl::enums::StarGift::Unique(gift), false) => gift,
        _ => return None,
    };
    let owned_id = if a.peer.is_some() && !a.prepaid_upgrade {
        owned_gift_id(a.peer.as_ref(), a.saved_id)
    } else if a.upgrade == m.out && (a.upgrade || private_chat_user(m).is_some()) {
        matches!(m.peer_id, tl::enums::Peer::User(_)).then(|| m.id.to_string())
    } else {
        None
    };
    let (origin, price) = unique_gift_origin(a);
    let mut map = serde_json::Map::new();
    map.insert("gift".into(), unique_gift_json(gift, users, chats));
    map.insert("origin".into(), json!(origin));
    if let Some((currency, amount)) = price {
        map.insert("last_resale_currency".into(), json!(currency));
        map.insert("last_resale_amount".into(), json!(amount));
    }
    // Transfer details only reach the gift's owner.
    if let (Some(_), Some(stars)) = (&owned_id, a.transfer_stars) {
        map.insert("transfer_star_count".into(), json!(stars));
        map.insert(
            "next_transfer_date".into(),
            json!(positive(a.can_transfer_at)),
        );
    }
    map.insert("owned_gift_id".into(), json!(owned_id));
    insert_text(&mut map, a.message.as_ref());
    map.insert("is_private".into(), json!(a.name_hidden));
    Some(("unique_gift", Value::Object(map)))
}

/// The `(service kind, value)` of a gift action.
pub(crate) fn action_fields(
    m: &tl::types::MessageService,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    match &m.action {
        tl::enums::MessageAction::StarGift(a) => gift_info(m, a, users, chats),
        tl::enums::MessageAction::StarGiftUnique(a) => unique_gift_info(m, a, users, chats),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::tests::tl_channel;

    fn sticker_document(id: i64) -> tl::enums::Document {
        tl::enums::Document::Document(tl::types::Document {
            id,
            access_hash: 7,
            file_reference: b"ref".to_vec(),
            date: 60,
            mime_type: "application/x-tgsticker".into(),
            size: 100,
            thumbs: None,
            video_thumbs: None,
            dc_id: 2,
            attributes: vec![tl::enums::DocumentAttribute::Sticker(
                tl::types::DocumentAttributeSticker {
                    mask: false,
                    alt: "🎁".into(),
                    stickerset: tl::enums::InputStickerSet::ShortName(
                        tl::types::InputStickerSetShortName {
                            short_name: "gifts".into(),
                        },
                    ),
                    mask_coords: None,
                },
            )],
        })
    }

    fn channel_peer() -> tl::enums::Peer {
        tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 9 })
    }

    fn tl_gift() -> tl::types::StarGift {
        tl::types::StarGift {
            limited: true,
            sold_out: false,
            birthday: false,
            require_premium: true,
            limited_per_user: true,
            peer_color_available: true,
            auction: false,
            id: 5170145012310081615,
            sticker: sticker_document(1),
            stars: 50,
            availability_remains: Some(10),
            availability_total: Some(100),
            availability_resale: None,
            convert_stars: 40,
            first_sale_date: None,
            last_sale_date: None,
            upgrade_stars: Some(25),
            resell_min_stars: None,
            title: None,
            released_by: Some(channel_peer()),
            per_user_total: Some(3),
            per_user_remains: Some(2),
            locked_until_date: None,
            auction_slug: None,
            gifts_per_round: None,
            auction_start_date: None,
            upgrade_variants: Some(40),
            background: Some(tl::enums::StarGiftBackground::Background(
                tl::types::StarGiftBackground {
                    center_color: 1,
                    edge_color: 2,
                    text_color: 3,
                },
            )),
        }
    }

    fn tl_unique_gift() -> tl::types::StarGiftUnique {
        tl::types::StarGiftUnique {
            require_premium: false,
            resale_ton_only: false,
            theme_available: false,
            burned: true,
            crafted: false,
            id: 99,
            gift_id: 5170145012310081615,
            title: "Plush Pepe".into(),
            slug: "PlushPepe-12".into(),
            num: 12,
            owner_id: None,
            owner_name: None,
            owner_address: None,
            attributes: vec![
                tl::enums::StarGiftAttribute::Model(tl::types::StarGiftAttributeModel {
                    crafted: true,
                    name: "Gold".into(),
                    document: sticker_document(2),
                    rarity: tl::enums::StarGiftAttributeRarity::Epic,
                }),
                tl::enums::StarGiftAttribute::Pattern(tl::types::StarGiftAttributePattern {
                    name: "Star".into(),
                    document: sticker_document(3),
                    rarity: tl::enums::StarGiftAttributeRarity::Rarity(
                        tl::types::StarGiftAttributeRarity { permille: 15 },
                    ),
                }),
                tl::enums::StarGiftAttribute::Backdrop(tl::types::StarGiftAttributeBackdrop {
                    name: "Night".into(),
                    backdrop_id: 4,
                    center_color: 10,
                    edge_color: 11,
                    pattern_color: 12,
                    text_color: 13,
                    rarity: tl::enums::StarGiftAttributeRarity::Rarity(
                        tl::types::StarGiftAttributeRarity { permille: 20 },
                    ),
                }),
            ],
            availability_issued: 12,
            availability_total: 1000,
            gift_address: None,
            resell_amount: None,
            released_by: None,
            value_amount: None,
            value_currency: None,
            value_usd_amount: None,
            theme_peer: None,
            peer_color: Some(tl::enums::PeerColor::Collectible(
                tl::types::PeerColorCollectible {
                    collectible_id: 1,
                    gift_emoji_id: 555,
                    background_emoji_id: 666,
                    accent_color: 0xff0000,
                    colors: vec![1, 2],
                    dark_accent_color: None,
                    dark_colors: None,
                },
            )),
            host_id: Some(channel_peer()),
            offer_min_stars: None,
            craft_chance_permille: None,
        }
    }

    fn service(action: tl::enums::MessageAction, out: bool) -> tl::types::MessageService {
        tl::types::MessageService {
            out,
            mentioned: false,
            media_unread: false,
            reactions_are_possible: false,
            silent: false,
            post: false,
            legacy: false,
            id: 42,
            from_id: None,
            peer_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 }),
            saved_peer_id: None,
            reply_to: None,
            date: 60,
            action,
            reactions: None,
            ttl_period: None,
        }
    }

    fn star_gift_action(prepaid_upgrade: bool) -> tl::types::MessageActionStarGift {
        tl::types::MessageActionStarGift {
            name_hidden: true,
            saved: false,
            converted: false,
            upgraded: false,
            refunded: false,
            can_upgrade: true,
            prepaid_upgrade,
            upgrade_separate: prepaid_upgrade,
            auction_acquired: false,
            gift: tl::enums::StarGift::Gift(tl_gift()),
            message: Some(tl::enums::TextWithEntities::Entities(
                tl::types::TextWithEntities {
                    text: "Enjoy".into(),
                    entities: vec![tl::enums::MessageEntity::Bold(
                        tl::types::MessageEntityBold {
                            offset: 0,
                            length: 5,
                        },
                    )],
                },
            )),
            convert_stars: Some(40),
            upgrade_msg_id: None,
            upgrade_stars: Some(25),
            from_id: None,
            peer: None,
            saved_id: None,
            prepaid_upgrade_hash: None,
            gift_msg_id: None,
            to_id: None,
            gift_num: Some(77),
        }
    }

    #[test]
    fn gifts() {
        let chats = [tl_channel(9, "Gifts Inc", false)];
        let value = gift_json(&tl_gift(), &[], &chats);
        assert_eq!(value["id"], "5170145012310081615");
        assert_eq!(value["sticker"]["emoji"], "🎁");
        assert_eq!(value["sticker"]["is_animated"], true);
        assert_eq!(value["star_count"], 50);
        assert_eq!(value["upgrade_star_count"], 25);
        assert_eq!(
            (&value["total_count"], &value["remaining_count"]),
            (&json!(100), &json!(10))
        );
        assert_eq!(value["personal_remaining_count"], 2);
        assert_eq!(value["background"]["text_color"], 3);
        assert_eq!(value["unique_gift_variant_count"], 40);
        assert_eq!(value["is_premium"], true);
        assert_eq!(value["has_colors"], true);
        assert_eq!(value["publisher_chat"]["title"], "Gifts Inc");

        // Unlimited gifts carry no counts.
        let mut gift = tl_gift();
        gift.availability_total = None;
        gift.per_user_total = None;
        let value = gift_json(&gift, &[], &[]);
        assert!(value["total_count"].is_null());
        assert!(value["personal_total_count"].is_null());
    }

    #[test]
    fn unique_gifts() {
        let value = unique_gift_json(&tl_unique_gift(), &[], &[]);
        assert_eq!(value["gift_id"], "5170145012310081615");
        assert_eq!(
            (&value["base_name"], &value["name"], &value["number"]),
            (&json!("Plush Pepe"), &json!("PlushPepe-12"), &json!(12))
        );
        assert_eq!(value["model"]["rarity"], "epic");
        assert_eq!(value["model"]["rarity_per_mille"], 0);
        assert!(value["model"]["sticker"]["file_unique_id"].is_string());
        assert_eq!(value["symbol"]["rarity_per_mille"], 15);
        assert_eq!(value["backdrop"]["colors"]["symbol_color"], 12);
        assert_eq!(value["is_burned"], true);
        assert_eq!(value["is_from_blockchain"], true);
        assert_eq!(value["colors"]["model_custom_emoji_id"], "555");
        assert_eq!(value["colors"]["dark_theme_main_color"], 0xff0000);
        assert_eq!(value["colors"]["dark_theme_other_colors"], json!([1, 2]));
        assert!(value["publisher_chat"].is_null());
    }

    #[test]
    fn gift_services() {
        let m = service(
            tl::enums::MessageAction::StarGift(star_gift_action(false)),
            false,
        );
        let (kind, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(kind, "gift");
        assert_eq!(value["owned_gift_id"], "42");
        assert_eq!(value["convert_star_count"], 40);
        assert_eq!(value["prepaid_upgrade_star_count"], 25);
        assert_eq!(value["can_be_upgraded"], true);
        assert_eq!(value["is_private"], true);
        assert_eq!(value["text"], "Enjoy");
        assert_eq!(value["entities"][0]["type"], "bold");
        assert_eq!(value["unique_gift_number"], 77);
        assert_eq!(value["gift"]["star_count"], 50);

        // An upgrade paid for later, seen by its payer.
        let m = service(
            tl::enums::MessageAction::StarGift(star_gift_action(true)),
            true,
        );
        let (kind, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(kind, "gift_upgrade_sent");
        assert_eq!(value["is_upgrade_separate"], true);
        assert!(value["owned_gift_id"].is_null());

        // A gift a channel owns.
        let mut action = star_gift_action(false);
        action.peer = Some(channel_peer());
        action.saved_id = Some(5);
        let m = service(tl::enums::MessageAction::StarGift(action), true);
        let (_, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(value["owned_gift_id"], "-1000000000009_5");
    }

    fn unique_action() -> tl::types::MessageActionStarGiftUnique {
        tl::types::MessageActionStarGiftUnique {
            upgrade: false,
            transferred: false,
            saved: false,
            refunded: false,
            prepaid_upgrade: false,
            assigned: false,
            from_offer: false,
            craft: false,
            name_hidden: false,
            gift: tl::enums::StarGift::Unique(tl_unique_gift()),
            can_export_at: None,
            transfer_stars: Some(100),
            from_id: None,
            peer: None,
            saved_id: None,
            resale_amount: None,
            can_transfer_at: Some(1000),
            can_resell_at: None,
            drop_original_details_stars: None,
            can_craft_at: None,
            message: None,
        }
    }

    #[test]
    fn unique_gift_services() {
        // A transfer received.
        let m = service(
            tl::enums::MessageAction::StarGiftUnique(unique_action()),
            false,
        );
        let (kind, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(kind, "unique_gift");
        assert_eq!(value["origin"], "transfer");
        assert_eq!(value["owned_gift_id"], "42");
        assert_eq!(value["transfer_star_count"], 100);
        assert_eq!(value["next_transfer_date"], 1000);
        assert_eq!(value["gift"]["name"], "PlushPepe-12");
        assert!(value.get("text").is_none());

        // A resale, seen by the seller: no transfer details.
        let mut action = unique_action();
        action.resale_amount = Some(tl::enums::StarsAmount::Amount(tl::types::StarsAmount {
            amount: 300,
            nanos: 0,
        }));
        let m = service(tl::enums::MessageAction::StarGiftUnique(action), true);
        let (_, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(value["origin"], "resale");
        assert_eq!(value["last_resale_currency"], "XTR");
        assert_eq!(value["last_resale_amount"], 300);
        assert!(value["owned_gift_id"].is_null());
        assert!(value.get("transfer_star_count").is_none());

        for (set, origin) in [
            (
                (|a: &mut tl::types::MessageActionStarGiftUnique| a.upgrade = true)
                    as fn(&mut tl::types::MessageActionStarGiftUnique),
                "upgrade",
            ),
            (|a| a.prepaid_upgrade = true, "gifted_upgrade"),
            (|a| a.from_offer = true, "offer"),
            (|a| a.assigned = true, "blockchain"),
            (|a| a.craft = true, "craft"),
        ] {
            let mut action = unique_action();
            set(&mut action);
            assert_eq!(unique_gift_origin(&action).0, origin);
        }

        // A refunded upgrade: the regular gift, as a `gift` service.
        let mut action = unique_action();
        action.refunded = true;
        action.gift = tl::enums::StarGift::Gift(tl_gift());
        let m = service(tl::enums::MessageAction::StarGiftUnique(action), false);
        let (kind, value) = action_fields(&m, &[], &[]).unwrap();
        assert_eq!(kind, "gift");
        assert_eq!(value["gift"]["star_count"], 50);
    }
}
