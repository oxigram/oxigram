//! HTML widgets (Bot API 10.4): widget messages, the queries widgets send to
//! the bot, and the HTML of a bot's profile widget.

use std::io::Read;

use flate2::read::{GzDecoder, ZlibDecoder};
use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::share_themes::ton_wallet_card_json;
use super::*;
use crate::file_id::b64_urlsafe_encode;

/// `Message.media` for an HTML widget.
pub(crate) const MEDIA_KIND_WIDGET: &str = "widget";

/// A widget's HTML from its raw `payload`: Telegram sends it gzipped (TDLib's
/// `WidgetManager::get_widget_html`). A payload that isn't compressed is
/// taken as the HTML itself, and bytes that aren't UTF-8 are replaced.
pub(crate) fn widget_html(payload: &[u8]) -> String {
    let mut html = Vec::new();
    if GzDecoder::new(payload).read_to_end(&mut html).is_ok() {
        return String::from_utf8_lossy(&html).into_owned();
    }
    html.clear();
    if ZlibDecoder::new(payload).read_to_end(&mut html).is_ok() {
        return String::from_utf8_lossy(&html).into_owned();
    }
    String::from_utf8_lossy(payload).into_owned()
}

/// Empty strings, which Telegram sends for absent data, as `None`.
fn non_empty(text: Option<&String>) -> Option<&str> {
    text.map(String::as_str).filter(|text| !text.is_empty())
}

/// A `messageMediaWidget` as the Bot API's `Widget`: the shared widget's id
/// (a string), its size (omitted when zero, i.e. not fixed), its HTML and
/// its public and per-message data.
pub(crate) fn widget_json(media: &tl::types::MessageMediaWidget) -> Value {
    json!({
        "id": media.widget_id.map(|id| id.to_string()),
        "width": (media.width > 0).then_some(media.width),
        "height": (media.height > 0).then_some(media.height),
        "html": widget_html(&media.payload),
        "public_data": non_empty(media.public_data.as_ref()),
        "chat_data": non_empty(media.chat_data.as_ref()),
    })
}

/// Standard base64 with padding, as the Bot API writes a wallet's
/// `state_init`.
fn b64_encode(data: &[u8]) -> String {
    let mut text: String = b64_urlsafe_encode(data)
        .chars()
        .map(|c| match c {
            '-' => '+',
            '_' => '/',
            c => c,
        })
        .collect();
    while !text.len().is_multiple_of(4) {
        text.push('=');
    }
    text
}

/// A user's TON wallet as the Bot API's `WidgetQueryWallet`: its balance a
/// decimal string of nanotons, its public key hex and its `StateInit`
/// base64, both only when both are known.
fn widget_query_wallet_json(wallet: &tl::enums::UserWallet) -> Value {
    let tl::enums::UserWallet::Wallet(wallet) = wallet;
    let mut value = json!({
        "address": wallet.address,
        "amount": wallet.balance.max(0).to_string(),
    });
    if let (Some(key), Some(state)) = (&wallet.public_key, &wallet.state_init)
        && !key.is_empty()
        && !state.is_empty()
    {
        let hex: String = key.iter().map(|b| format!("{b:02x}")).collect();
        value["public_key"] = json!(hex);
        value["state_init"] = json!(b64_encode(state));
    }
    value
}

/// A query's kind as the Bot API's `WidgetQueryType*` (`type`: `data`,
/// `sign_data` or `sent_transaction`); data sent with the user's wallet
/// card carries it in `wallet_card`.
fn widget_query_type_json(
    query_type: &tl::enums::WidgetQueryType,
    wallet_card: Option<&tl::enums::wallet::Card>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    match query_type {
        tl::enums::WidgetQueryType::Data(data) => json!({
            "type": "data",
            "wallet_card": wallet_card
                .filter(|_| data.with_wallet)
                .map(|card| ton_wallet_card_json(card, users, chats)),
        }),
        tl::enums::WidgetQueryType::SignData(sign) => {
            let tl::enums::DataJson::Json(sign_data) = &sign.sign_data;
            json!({
                "type": "sign_data",
                "wallet": widget_query_wallet_json(&sign.wallet),
                "sign_data": sign_data.data,
            })
        }
        tl::enums::WidgetQueryType::SentTransaction(sent) => json!({
            "type": "sent_transaction",
            "wallet": widget_query_wallet_json(&sent.wallet),
            "msg_hash": sent.msg_hash,
        }),
    }
}

/// The fields every widget query has: its id, sender, kind and data.
fn query_fields(
    query_id: i64,
    user_id: i64,
    query_type: &tl::enums::WidgetQueryType,
    wallet_card: Option<&tl::enums::wallet::Card>,
    data: &[u8],
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    json!({
        "id": query_id.to_string(),
        "from_user": user_or_stub(users, user_id),
        "type": widget_query_type_json(query_type, wallet_card, users, chats),
        "data": String::from_utf8_lossy(data),
    })
}

/// A query from a widget in a message the bot sent, as envelope
/// `widget_query` (the Bot API's `WidgetQuery`).
pub(crate) fn widget_query_json(
    update: &tl::types::UpdateBotWidgetQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let mut query = query_fields(
        update.query_id,
        update.user_id,
        &update.query_type,
        update.wallet_card.as_ref(),
        &update.data,
        users,
        chats,
    );
    query["chat"] = raw_peer_chat_json(&update.peer, users, chats);
    query["message_id"] = json!(update.msg_id);
    query["inline_message_id"] = Value::Null;
    query["chat_instance"] = json!(update.chat_instance.to_string());
    // the Bot API names the chat type for inline messages only
    query["chat_type"] = Value::Null;
    query["widget_id"] = json!(update.widget_id.map(|id| id.to_string()));
    versioned(json!({"type": "widget_query", "widget_query": query}))
}

/// A query from a widget in a message sent through the bot in inline mode,
/// as envelope `widget_query`.
pub(crate) fn inline_widget_query_json(
    update: &tl::types::UpdateInlineBotWidgetQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let mut query = query_fields(
        update.query_id,
        update.user_id,
        &update.query_type,
        update.wallet_card.as_ref(),
        &update.data,
        users,
        chats,
    );
    query["chat"] = Value::Null;
    query["message_id"] = Value::Null;
    query["inline_message_id"] = json!(pack_inline_message_id(&update.inline_message_id));
    query["chat_instance"] = json!(update.chat_instance.to_string());
    query["chat_type"] = json!((!update.chat_type.is_empty()).then_some(&update.chat_type));
    query["widget_id"] = json!(update.widget_id.map(|id| id.to_string()));
    versioned(json!({"type": "widget_query", "widget_query": query}))
}

/// A query from a shared widget the bot created, in a message forwarded
/// elsewhere, as envelope `shared_widget_query` (the Bot API's
/// `SharedWidgetQuery`).
pub(crate) fn shared_widget_query_json(
    update: &tl::types::UpdateBotWidgetCopyQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let mut query = query_fields(
        update.query_id,
        update.user_id,
        &update.query_type,
        update.wallet_card.as_ref(),
        &update.data,
        users,
        chats,
    );
    query["widget_id"] = json!(update.widget_id.to_string());
    versioned(json!({"type": "shared_widget_query", "shared_widget_query": query}))
}

/// A query from the bot's profile widget, as envelope
/// `profile_widget_query` (TDLib's `updateNewBotProfileWidgetQuery`; the
/// Bot API has none).
pub(crate) fn profile_widget_query_json(
    update: &tl::types::UpdateBotProfileWidgetQuery,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let query = query_fields(
        update.query_id,
        update.user_id,
        &update.query_type,
        update.wallet_card.as_ref(),
        &update.data,
        users,
        chats,
    );
    versioned(json!({"type": "profile_widget_query", "profile_widget_query": query}))
}

#[cfg(test)]
pub(crate) mod tests {
    use std::io::Write;

    use flate2::Compression;
    use flate2::write::GzEncoder;

    use super::*;

    /// `html` as Telegram sends a widget's payload.
    pub(crate) fn gzipped(html: &str) -> Vec<u8> {
        let mut encoder = GzEncoder::new(Vec::new(), Compression::best());
        encoder.write_all(html.as_bytes()).unwrap();
        encoder.finish().unwrap()
    }

    pub(crate) fn raw_widget() -> tl::types::MessageMediaWidget {
        tl::types::MessageMediaWidget {
            is_copy: false,
            can_query: true,
            background_query: false,
            width: 320,
            height: 0,
            payload: gzipped("<b>hi</b>"),
            public_data: Some("{\"n\":1}".into()),
            public_data_hash: Some(7),
            chat_data: Some(String::new()),
            widget_id: Some(99),
        }
    }

    #[test]
    fn widgets_carry_their_html_size_and_data() {
        assert_eq!(
            widget_json(&raw_widget()),
            json!({"id": "99", "width": 320, "height": null, "html": "<b>hi</b>",
                   "public_data": "{\"n\":1}", "chat_data": null})
        );
    }

    #[test]
    fn widget_messages_have_the_widget_kind() {
        let media = tl::enums::MessageMedia::Widget(raw_widget());
        let fields = crate::convert::media_object_fields(Some(&media), &[], &[]);
        assert_eq!(fields["media"], MEDIA_KIND_WIDGET);
        assert_eq!(fields["widget"]["id"], "99");
        assert!(fields["photo"].is_null());
    }

    fn wallet() -> tl::enums::UserWallet {
        tl::enums::UserWallet::Wallet(tl::types::UserWallet {
            address: "UQabc".into(),
            balance: 1_500_000_000,
            public_key: Some(vec![0xde, 0xad]),
            state_init: Some(vec![0xfb, 0xff]),
        })
    }

    #[test]
    fn widget_queries_from_messages() {
        let update = tl::types::UpdateBotWidgetQuery {
            query_id: 11,
            query_type: tl::enums::WidgetQueryType::Data(tl::types::WidgetQueryTypeData {
                with_wallet: false,
            }),
            user_id: 5,
            peer: tl::enums::Peer::User(tl::types::PeerUser { user_id: 5 }),
            msg_id: 3,
            chat_instance: -9,
            chat_type: String::new(),
            data: b"tap".to_vec(),
            widget_id: None,
            wallet_card: None,
        };
        let value = widget_query_json(&update, &[], &[]);
        assert_eq!(value["type"], "widget_query");
        let query = &value["widget_query"];
        assert_eq!(query["id"], "11");
        assert_eq!(query["from_user"]["id"], 5);
        assert_eq!(query["chat"]["id"], 5);
        assert_eq!(
            (query["message_id"].clone(), query["chat_instance"].clone()),
            (json!(3), json!("-9"))
        );
        assert_eq!(query["type"], json!({"type": "data", "wallet_card": null}));
        assert_eq!(query["data"], "tap");
        assert!(query["widget_id"].is_null() && query["inline_message_id"].is_null());
    }

    #[test]
    fn signed_and_sent_transaction_queries_carry_the_wallet() {
        let update = tl::types::UpdateBotWidgetCopyQuery {
            query_id: 12,
            query_type: tl::enums::WidgetQueryType::SignData(tl::types::WidgetQueryTypeSignData {
                wallet: wallet(),
                sign_data: tl::enums::DataJson::Json(tl::types::DataJson {
                    data: "{\"t\":1}".into(),
                }),
            }),
            user_id: 6,
            data: b"x".to_vec(),
            widget_id: 77,
            wallet_card: None,
        };
        let value = shared_widget_query_json(&update, &[], &[]);
        assert_eq!(value["type"], "shared_widget_query");
        let query = &value["shared_widget_query"];
        assert_eq!(query["widget_id"], "77");
        assert_eq!(
            query["type"],
            json!({"type": "sign_data", "sign_data": "{\"t\":1}",
                   "wallet": {"address": "UQabc", "amount": "1500000000",
                              "public_key": "dead", "state_init": "+/8="}})
        );

        let update = tl::types::UpdateBotProfileWidgetQuery {
            query_id: 13,
            query_type: tl::enums::WidgetQueryType::SentTransaction(
                tl::types::WidgetQueryTypeSentTransaction {
                    wallet: tl::enums::UserWallet::Wallet(tl::types::UserWallet {
                        address: "UQx".into(),
                        balance: -1,
                        public_key: None,
                        state_init: None,
                    }),
                    msg_hash: "h".into(),
                },
            ),
            user_id: 7,
            data: Vec::new(),
            wallet_card: None,
        };
        let value = profile_widget_query_json(&update, &[], &[]);
        assert_eq!(
            value["profile_widget_query"]["type"],
            json!({"type": "sent_transaction", "msg_hash": "h",
                   "wallet": {"address": "UQx", "amount": "0"}})
        );
    }

    #[test]
    fn inline_widget_queries_carry_the_wallet_card_they_were_sent_with() {
        let card = tl::enums::wallet::Card::Card(tl::types::wallet::Card {
            stickers: None,
            bg_nft_item: None,
            address: "UQc".into(),
            balance: 5,
        });
        let update = tl::types::UpdateInlineBotWidgetQuery {
            query_id: 14,
            query_type: tl::enums::WidgetQueryType::Data(tl::types::WidgetQueryTypeData {
                with_wallet: true,
            }),
            user_id: 8,
            inline_message_id: tl::enums::InputBotInlineMessageId::Id(
                tl::types::InputBotInlineMessageId {
                    dc_id: 2,
                    id: 3,
                    access_hash: 4,
                },
            ),
            chat_instance: 1,
            chat_type: "group".into(),
            data: b"d".to_vec(),
            widget_id: Some(15),
            wallet_card: Some(card),
        };
        let query = &inline_widget_query_json(&update, &[], &[])["widget_query"];
        assert_eq!(query["chat_type"], "group");
        assert!(query["chat"].is_null() && query["message_id"].is_null());
        assert!(query["inline_message_id"].is_string());
        assert_eq!(query["widget_id"], "15");
        assert_eq!(query["type"]["wallet_card"]["address"], "UQc");
        assert_eq!(query["type"]["wallet_card"]["amount"], "5");
    }

    #[test]
    fn widget_html_is_gunzipped() {
        assert_eq!(widget_html(&gzipped("<p>hé</p>")), "<p>hé</p>");
    }

    #[test]
    fn widget_html_takes_zlib_and_plain_payloads() {
        let mut encoder = flate2::write::ZlibEncoder::new(Vec::new(), Compression::best());
        encoder.write_all(b"<i>z</i>").unwrap();
        assert_eq!(widget_html(&encoder.finish().unwrap()), "<i>z</i>");
        assert_eq!(widget_html(b"<b>plain</b>"), "<b>plain</b>");
    }
}
