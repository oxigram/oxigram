//! Reply markup (inline and reply keyboards) as schema JSON.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::b64_urlsafe_encode;

use super::*;

/// A message's reply markup as schema `reply_markup`, tagged by `type`:
/// `inline` (`inline_keyboard` rows), `reply` (`keyboard` rows and its
/// flags), `remove` or `force_reply`; the field names are Pyrogram's.
/// Keyboards also carry their `force_reply` flag (past Pyrogram 2.0.106).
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
            "force_reply": m.force_reply,
        }),
        tl::enums::ReplyMarkup::ReplyKeyboardMarkup(m) => json!({
            "type": "reply",
            "keyboard": reply_rows(&m.rows),
            "is_persistent": m.persistent,
            "resize_keyboard": m.resize,
            "one_time_keyboard": m.single_use,
            "selective": m.selective,
            "placeholder": m.placeholder,
            "force_reply": m.force_reply,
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

/// A button's style (past Pyrogram 2.0.106) added to its JSON: `style`
/// (the Bot API's `"primary"`, `"danger"` or `"success"`) and
/// `icon_custom_emoji_id`, each only when set.
fn with_style(mut value: Value, style: Option<&tl::enums::KeyboardButtonStyle>) -> Value {
    let (Some(tl::enums::KeyboardButtonStyle::Style(style)), Value::Object(map)) =
        (style, &mut value)
    else {
        return value;
    };
    let color = if style.bg_primary {
        Some("primary")
    } else if style.bg_danger {
        Some("danger")
    } else if style.bg_success {
        Some("success")
    } else {
        None
    };
    if let Some(color) = color {
        map.insert("style".into(), json!(color));
    }
    if let Some(icon) = style.icon {
        map.insert("icon_custom_emoji_id".into(), json!(icon.to_string()));
    }
    value
}

/// One inline keyboard button with Pyrogram's field names. Callback data
/// that is not UTF-8 travels as `callback_data_b64`.
pub(crate) fn inline_button_json(button: &tl::enums::KeyboardInlineButton) -> Value {
    let tl::enums::KeyboardInlineButton::Button(button) = button;
    with_style(inline_button_action_json(button), button.style.as_ref())
}

fn inline_button_action_json(button: &tl::types::KeyboardInlineButton) -> Value {
    use tl::enums::InlineButtonType as T;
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
        T::Buy => json!({"text": text, "pay": true}),
        T::WebView(b) => json!({"text": text, "web_app_url": b.url}),
        T::Disabled => json!({"text": text, "disabled": true}),
        // Kinds Pyrogram has no field for: the text alone.
        T::InputInlineButtonTypeUrlAuth(_) | T::InputInlineButtonTypeUserProfile(_) => {
            json!({"text": text})
        }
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
    let tl::enums::KeyboardButton::Button(button) = button;
    with_style(keyboard_button_action_json(button), button.style.as_ref())
}

fn keyboard_button_action_json(button: &tl::types::KeyboardButton) -> Value {
    use tl::enums::ButtonType as T;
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

#[cfg(test)]
mod tests {
    use super::*;

    fn style(primary: bool, danger: bool, icon: Option<i64>) -> tl::enums::KeyboardButtonStyle {
        tl::enums::KeyboardButtonStyle::Style(tl::types::KeyboardButtonStyle {
            bg_primary: primary,
            bg_danger: danger,
            bg_success: false,
            icon,
        })
    }

    #[test]
    fn buttons_carry_their_style_and_icon() {
        let button = tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
            style: Some(style(false, true, Some(5_368_324_170_671_202_286))),
            text: "delete".into(),
            r#type: tl::enums::InlineButtonType::Callback(tl::types::InlineButtonTypeCallback {
                requires_password: false,
                data: b"del".to_vec(),
            }),
        });
        assert_eq!(
            inline_button_json(&button),
            json!({"text": "delete", "callback_data": "del", "style": "danger",
                   "icon_custom_emoji_id": "5368324170671202286"})
        );
        let button = tl::enums::KeyboardButton::Button(tl::types::KeyboardButton {
            style: Some(style(true, false, None)),
            text: "go".into(),
            r#type: tl::enums::ButtonType::Default,
        });
        assert_eq!(
            keyboard_button_json(&button),
            json!({"text": "go", "style": "primary"})
        );
        // An unstyled button gains no keys.
        let button = tl::enums::KeyboardButton::Button(tl::types::KeyboardButton {
            style: None,
            text: "go".into(),
            r#type: tl::enums::ButtonType::Default,
        });
        assert_eq!(keyboard_button_json(&button), json!({"text": "go"}));
    }

    #[test]
    fn disabled_buttons_and_force_reply_keyboards() {
        let markup = tl::enums::ReplyMarkup::ReplyInlineMarkup(tl::types::ReplyInlineMarkup {
            force_reply: true,
            rows: vec![tl::enums::KeyboardInlineButtonRow::Row(
                tl::types::KeyboardInlineButtonRow {
                    buttons: vec![tl::enums::KeyboardInlineButton::Button(
                        tl::types::KeyboardInlineButton {
                            style: None,
                            text: "soon".into(),
                            r#type: tl::enums::InlineButtonType::Disabled,
                        },
                    )],
                },
            )],
        });
        let value = reply_markup_json(Some(&markup));
        assert_eq!(value["force_reply"], true);
        assert_eq!(
            value["inline_keyboard"][0][0],
            json!({"text": "soon", "disabled": true})
        );
    }
}
