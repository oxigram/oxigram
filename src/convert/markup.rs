//! Reply markup (inline and reply keyboards) as schema JSON.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::b64_urlsafe_encode;

use super::*;

/// A message's reply markup as schema `reply_markup`, tagged by `type`:
/// `inline` (`inline_keyboard` rows), `reply` (`keyboard` rows and its
/// flags), `remove` or `force_reply`; the field names are Pyrogram's.
pub(crate) fn reply_markup_json(markup: Option<&tl::enums::ReplyMarkup>) -> Value {
    let Some(markup) = markup else {
        return Value::Null;
    };
    let reply_rows = |rows: &[tl::enums::KeyboardButtonRow]| -> Vec<Vec<Value>> {
        rows.iter()
            .map(|tl::enums::KeyboardButtonRow::Row(row)| {
                row.buttons.iter().map(keyboard_button_json).collect()
            })
            .collect()
    };
    let inline_rows = |rows: &[tl::enums::KeyboardInlineButtonRow]| -> Vec<Vec<Value>> {
        rows.iter()
            .map(|tl::enums::KeyboardInlineButtonRow::Row(row)| {
                row.buttons.iter().map(inline_button_json).collect()
            })
            .collect()
    };
    versioned(match markup {
        tl::enums::ReplyMarkup::ReplyInlineMarkup(m) => json!({
            "type": "inline",
            "inline_keyboard": inline_rows(&m.rows),
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardMarkup(m) => json!({
            "type": "reply",
            "keyboard": reply_rows(&m.rows),
            "is_persistent": m.persistent,
            "resize_keyboard": m.resize,
            "one_time_keyboard": m.single_use,
            "selective": m.selective,
            "placeholder": m.placeholder,
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardHide(m) => json!({
            "type": "remove",
            "selective": m.selective,
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardForceReply(m) => json!({
            "type": "force_reply",
            "selective": m.selective,
            "placeholder": m.placeholder,
        }),
    })
}

/// One inline keyboard button with Pyrogram's field names. Callback data
/// that is not UTF-8 travels as `callback_data_b64`.
pub(crate) fn inline_button_json(button: &tl::enums::KeyboardInlineButton) -> Value {
    use tl::enums::InlineButtonType as T;
    let tl::enums::KeyboardInlineButton::Button(button) = button;
    let text = &button.text;
    match &button.r#type {
        T::Callback(b) => match std::str::from_utf8(&b.data) {
            Ok(data) => json!({"text": text, "callback_data": data}),
            Err(_) => json!({
                "text": text,
                "callback_data_b64": b64_urlsafe_encode(&b.data),
            }),
        },
        T::Url(b) => json!({"text": text, "url": b.url}),
        T::UrlAuth(b) => json!({
            "text": text,
            "login_url": {"url": b.url, "forward_text": b.fwd_text, "button_id": b.button_id},
        }),
        T::UserProfile(b) => json!({"text": text, "user_id": b.user_id}),
        T::SwitchInline(b) if b.same_peer => {
            json!({"text": text, "switch_inline_query_current_chat": b.query})
        }
        // a button limited to some chats also keeps the plain query, as
        // Pyrogram read it
        T::SwitchInline(b) => match &b.peer_types {
            Some(types) => json!({
                "text": text,
                "switch_inline_query": b.query,
                "switch_inline_query_chosen_chat": chosen_chat_json(&b.query, types),
            }),
            None => json!({"text": text, "switch_inline_query": b.query}),
        },
        T::Copy(b) => json!({"text": text, "copy_text": b.copy_text}),
        T::Game => json!({"text": text, "callback_game": true}),
        T::WebView(b) => json!({"text": text, "web_app_url": b.url}),
        // Kinds Pyrogram has no field for: the text alone.
        T::InputInlineButtonTypeUrlAuth(_)
        | T::InputInlineButtonTypeUserProfile(_)
        | T::Buy
        | T::Disabled => json!({"text": text}),
    }
}

/// The chats a chosen-chat inline button lets the user pick, as the Bot
/// API's `SwitchInlineQueryChosenChat`.
pub(crate) fn chosen_chat_json(query: &str, types: &[tl::enums::InlineQueryPeerType]) -> Value {
    use tl::enums::InlineQueryPeerType as P;
    let has = |wanted: fn(&P) -> bool| types.iter().any(wanted);
    json!({
        "query": query,
        "allow_user_chats": has(|t| matches!(t, P::Pm | P::SameBotPm)),
        "allow_bot_chats": has(|t| matches!(t, P::BotPm)),
        "allow_group_chats": has(|t| matches!(t, P::Chat | P::Megagroup)),
        "allow_channel_chats": has(|t| matches!(t, P::Broadcast)),
    })
}

/// One reply keyboard button with Pyrogram's field names.
pub(crate) fn keyboard_button_json(button: &tl::enums::KeyboardButton) -> Value {
    use tl::enums::ButtonType as T;
    let tl::enums::KeyboardButton::Button(button) = button;
    let text = &button.text;
    match &button.r#type {
        T::SimpleWebView(b) => json!({"text": text, "web_app_url": b.url}),
        T::RequestPhone => json!({"text": text, "request_contact": true}),
        T::RequestGeoLocation => json!({"text": text, "request_location": true}),
        T::RequestPeer(b) => {
            match shared_peers::request_button_json(b.button_id, &b.peer_type, b.max_quantity) {
                Some((key, value)) => json!({"text": text, key: value}),
                None => json!({"text": text}),
            }
        }
        // Plain buttons, and kinds Pyrogram has no field for: the text alone.
        T::Default | T::RequestPoll(_) | T::InputButtonTypeRequestPeer(_) => {
            json!({"text": text})
        }
    }
}
