//! Share themes and TON wallet cards (past Pyrogram 2.0.106), as `get_chat`
//! adds them to its chat: the Bot API's `ChatShareTheme` kinds and their
//! backdrops, and `TonWalletCard` with its stickers and NFTs.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::gifts::unique_gift_json;
use super::stories::position_json;

/// An emoji as schema `emoji_type` (the Bot API's `EmojiType`); `None` for
/// a reaction that is no emoji.
fn emoji_type_json(reaction: &tl::enums::Reaction) -> Option<Value> {
    match reaction {
        tl::enums::Reaction::Emoji(r) => Some(json!({"type": "emoji", "emoji": r.emoticon})),
        tl::enums::Reaction::CustomEmoji(r) => Some(json!({
            "type": "custom_emoji",
            "custom_emoji_id": r.document_id.to_string(),
        })),
        tl::enums::Reaction::Empty | tl::enums::Reaction::Paid => None,
    }
}

/// The unique gift behind a `StarGift`, as schema `unique_gift`.
fn unique_gift(
    gift: &tl::enums::StarGift,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<Value> {
    match gift {
        tl::enums::StarGift::Unique(gift) => Some(unique_gift_json(gift, users, chats)),
        tl::enums::StarGift::Gift(_) => None,
    }
}

/// A share theme as schema `share_theme` (the Bot API's `ChatShareTheme`):
/// `emoji` or `unique_gift`; `null` for the default theme.
pub(crate) fn share_theme_json(
    theme: &tl::enums::ShareTheme,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match theme {
        tl::enums::ShareTheme::EmojiBackdrop(t) => json!({
            "type": "emoji",
            "emojis": t.emojis.iter().flatten().filter_map(emoji_type_json).collect::<Vec<_>>(),
            "background_backdrop_id": t.backdrop_id,
        }),
        tl::enums::ShareTheme::Gift(t) => match unique_gift(&t.stargift, users, chats) {
            Some(gift) => json!({"type": "unique_gift", "gift": gift}),
            None => Value::Null,
        },
        tl::enums::ShareTheme::Default | tl::enums::ShareTheme::InputShareThemeGift(_) => {
            Value::Null
        }
    }
}

/// The backdrops a share theme may use, as schema `share_theme_backdrops`
/// (the Bot API's `ChatShareThemeBackdrops`).
pub(crate) fn share_theme_backdrops_json(reply: &tl::enums::ShareThemeBackdrops) -> Value {
    let backdrops: Vec<Value> = match reply {
        tl::enums::ShareThemeBackdrops::Backdrops(b) => b
            .backdrops
            .iter()
            .map(|tl::enums::ShareThemeBackdropOption::Option(o)| {
                json!({
                    "id": o.backdrop_id,
                    "name": o.name,
                    "colors": {
                        "center_color": o.center_color,
                        "edge_color": o.edge_color,
                        "symbol_color": o.pattern_color,
                        "text_color": o.text_color,
                    },
                })
            })
            .collect(),
        tl::enums::ShareThemeBackdrops::NotModified => Vec::new(),
    };
    json!({"backdrops": backdrops})
}

/// An NFT as schema `ton_nft` (the Bot API's `TonNft`).
fn ton_nft_json(
    nft: &tl::enums::wallet::NftItem,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::wallet::NftItem::Item(nft) = nft;
    json!({
        "address": nft.address,
        "collection_address": nft.collection_address,
        "index": nft.index,
        "name": nft.name.as_deref().unwrap_or_default(),
        "description": nft.description.as_deref().unwrap_or_default(),
        "attributes": nft.attributes.as_ref().map(|attributes| {
            attributes
                .iter()
                .map(|tl::enums::wallet::NftAttribute::Attribute(a)| {
                    json!({"trait_type": a.trait_type, "value": a.value})
                })
                .collect::<Vec<_>>()
        }),
        "gift": nft.gift.as_ref().and_then(|gift| unique_gift(gift, users, chats)),
    })
}

/// A TON wallet card as schema `ton_wallet_card` (the Bot API's
/// `TonWalletCard`); the balance is a decimal string of nanotons.
pub(crate) fn ton_wallet_card_json(
    card: &tl::enums::wallet::Card,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::wallet::Card::Card(card) = card;
    let stickers: Vec<Value> = card
        .stickers
        .iter()
        .flatten()
        .map(|tl::enums::wallet::CardSticker::Sticker(s)| {
            json!({
                "position": position_json(&s.coordinates),
                "nft": ton_nft_json(&s.nft, users, chats),
            })
        })
        .collect();
    json!({
        "address": card.address,
        "amount": card.balance.to_string(),
        "stickers": stickers,
        "background_nft_address": card.bg_nft_item.as_ref().map(
            |tl::enums::wallet::NftItem::Item(nft)| nft.address.as_str()
        ),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn nft(address: &str) -> tl::enums::wallet::NftItem {
        tl::enums::wallet::NftItem::Item(tl::types::wallet::NftItem {
            collection_address: Some("EQcoll".into()),
            address: address.into(),
            owner_address: "UQowner".into(),
            index: "7".into(),
            name: Some("Cat #7".into()),
            description: None,
            image: None,
            image_small: None,
            content_url: None,
            lottie: None,
            attributes: Some(vec![tl::enums::wallet::NftAttribute::Attribute(
                tl::types::wallet::NftAttribute {
                    trait_type: "Fur".into(),
                    value: "Gold".into(),
                },
            )]),
            extra: None,
            gift: None,
        })
    }

    #[test]
    fn share_themes() {
        let theme = tl::enums::ShareTheme::EmojiBackdrop(tl::types::ShareThemeEmojiBackdrop {
            backdrop_id: Some(4),
            emojis: Some(vec![
                tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                    emoticon: "🔥".into(),
                }),
                tl::enums::Reaction::CustomEmoji(tl::types::ReactionCustomEmoji {
                    document_id: 99,
                }),
                tl::enums::Reaction::Paid,
            ]),
        });
        assert_eq!(
            share_theme_json(&theme, &[], &[]),
            json!({"type": "emoji", "background_backdrop_id": 4, "emojis": [
                {"type": "emoji", "emoji": "🔥"},
                {"type": "custom_emoji", "custom_emoji_id": "99"},
            ]})
        );
        assert!(share_theme_json(&tl::enums::ShareTheme::Default, &[], &[]).is_null());
    }

    #[test]
    fn share_theme_backdrops() {
        let reply = tl::enums::ShareThemeBackdrops::Backdrops(tl::types::ShareThemeBackdrops {
            hash: 1,
            backdrops: vec![tl::enums::ShareThemeBackdropOption::Option(
                tl::types::ShareThemeBackdropOption {
                    backdrop_id: 3,
                    name: "Sky".into(),
                    center_color: 1,
                    edge_color: 2,
                    pattern_color: 3,
                    text_color: 4,
                },
            )],
        });
        let value = share_theme_backdrops_json(&reply);
        assert_eq!(value["backdrops"][0]["id"], 3);
        assert_eq!(value["backdrops"][0]["colors"]["symbol_color"], 3);
        assert_eq!(
            share_theme_backdrops_json(&tl::enums::ShareThemeBackdrops::NotModified),
            json!({"backdrops": []})
        );
    }

    #[test]
    fn ton_wallet_cards() {
        let card = tl::enums::wallet::Card::Card(tl::types::wallet::Card {
            stickers: Some(vec![tl::enums::wallet::CardSticker::Sticker(
                tl::types::wallet::CardSticker {
                    coordinates: tl::enums::MediaAreaCoordinates::Coordinates(
                        tl::types::MediaAreaCoordinates {
                            x: 50.0,
                            y: 40.0,
                            w: 10.0,
                            h: 12.0,
                            rotation: 0.0,
                            radius: None,
                        },
                    ),
                    nft: nft("EQnft"),
                },
            )]),
            bg_nft_item: Some(nft("EQnft")),
            address: "UQwallet".into(),
            balance: 2_500_000_000,
        });
        let value = ton_wallet_card_json(&card, &[], &[]);
        assert_eq!(value["address"], "UQwallet");
        assert_eq!(value["amount"], "2500000000");
        assert_eq!(value["background_nft_address"], "EQnft");
        let sticker = &value["stickers"][0];
        assert_eq!(sticker["position"]["x"], 50.0);
        assert_eq!(sticker["nft"]["name"], "Cat #7");
        assert_eq!(sticker["nft"]["description"], "");
        assert_eq!(
            sticker["nft"]["attributes"],
            json!([{"trait_type": "Fur", "value": "Gold"}])
        );
        assert!(sticker["nft"]["gift"].is_null());
    }
}
