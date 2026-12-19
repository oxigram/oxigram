//! Reply markups from the JSON the Python layer serializes them to: inline
//! keyboards, reply keyboards, keyboard removal and force-reply. Anything the
//! core cannot represent is an error, never a silently dropped keyboard.
//!
//! ```text
//! {"type": "inline", "rows": [[button, …], …]}
//! {"type": "reply", "rows": [[button, …], …], "resize", "single_use",
//!  "selective", "persistent", "placeholder"}
//! {"type": "remove", "selective"}
//! {"type": "force_reply", "selective", "placeholder"}
//! ```

use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::Value;

use crate::client::bridge::config_err;
use crate::file_id::b64_urlsafe_decode;

/// The markup a send or edit carries; `None` when the call has none.
pub(crate) fn reply_markup_from_json(
    markup: Option<&str>,
) -> PyResult<Option<tl::enums::ReplyMarkup>> {
    let Some(markup) = markup else {
        return Ok(None);
    };
    let value: Value = serde_json::from_str(markup)
        .map_err(|e| config_err(format!("invalid reply markup: {e}")))?;
    let flag = |name: &str| value.get(name).and_then(Value::as_bool).unwrap_or(false);
    let placeholder = || {
        value
            .get("placeholder")
            .and_then(Value::as_str)
            .map(str::to_string)
    };

    let markup = match value.get("type").and_then(Value::as_str) {
        Some("inline") => tl::enums::ReplyMarkup::ReplyInlineMarkup(tl::types::ReplyInlineMarkup {
            rows: rows(&value, inline_button)?,
        }),
        Some("reply") => {
            tl::enums::ReplyMarkup::ReplyKeyboardMarkup(tl::types::ReplyKeyboardMarkup {
                resize: flag("resize"),
                single_use: flag("single_use"),
                selective: flag("selective"),
                persistent: flag("persistent"),
                rows: rows(&value, reply_button)?,
                placeholder: placeholder(),
            })
        }
        Some("remove") => tl::enums::ReplyMarkup::ReplyKeyboardHide(tl::types::ReplyKeyboardHide {
            selective: flag("selective"),
        }),
        Some("force_reply") => {
            tl::enums::ReplyMarkup::ReplyKeyboardForceReply(tl::types::ReplyKeyboardForceReply {
                single_use: false,
                selective: flag("selective"),
                placeholder: placeholder(),
            })
        }
        other => return Err(config_err(format!("unknown reply markup type {other:?}"))),
    };
    Ok(Some(markup))
}

fn rows(
    markup: &Value,
    button: fn(&Value, String) -> PyResult<tl::enums::KeyboardButton>,
) -> PyResult<Vec<tl::enums::KeyboardButtonRow>> {
    let rows = markup
        .get("rows")
        .and_then(Value::as_array)
        .ok_or_else(|| config_err("a keyboard needs its rows"))?;
    rows.iter()
        .map(|row| {
            let buttons = row
                .as_array()
                .ok_or_else(|| config_err("every keyboard row must be a list of buttons"))?
                .iter()
                .map(|value| {
                    let text = value
                        .get("text")
                        .and_then(Value::as_str)
                        .ok_or_else(|| config_err("every button needs its text"))?;
                    button(value, text.to_string())
                })
                .collect::<PyResult<Vec<_>>>()?;
            Ok(tl::enums::KeyboardButtonRow::Row(
                tl::types::KeyboardButtonRow { buttons },
            ))
        })
        .collect()
}

fn inline_button(button: &Value, text: String) -> PyResult<tl::enums::KeyboardButton> {
    let field = |name: &str| button.get(name).and_then(Value::as_str);
    if let Some(data) = field("callback_data") {
        return Ok(callback_button(text, data.as_bytes().to_vec()));
    }
    // Binary callback data, URL-safe base64 without padding.
    if let Some(encoded) = field("callback_data_b64") {
        let data = b64_urlsafe_decode(encoded)
            .ok_or_else(|| config_err("invalid base64 callback data"))?;
        return Ok(callback_button(text, data));
    }
    if let Some(url) = field("url") {
        return Ok(tl::enums::KeyboardButton::Url(
            tl::types::KeyboardButtonUrl {
                style: None,
                text,
                url: url.to_string(),
            },
        ));
    }
    if let Some(login) = button.get("login_url") {
        return login_url_button(login, text);
    }
    if let Some(user_id) = button.get("user_id").and_then(Value::as_i64) {
        let access_hash = button
            .get("access_hash")
            .and_then(Value::as_i64)
            .unwrap_or(0);
        return Ok(tl::enums::KeyboardButton::InputKeyboardButtonUserProfile(
            tl::types::InputKeyboardButtonUserProfile {
                style: None,
                text,
                user_id: tl::enums::InputUser::User(tl::types::InputUser {
                    user_id,
                    access_hash,
                }),
            },
        ));
    }
    for (name, same_peer) in [
        ("switch_inline_query", false),
        ("switch_inline_query_current_chat", true),
    ] {
        if let Some(query) = field(name) {
            return Ok(tl::enums::KeyboardButton::SwitchInline(
                tl::types::KeyboardButtonSwitchInline {
                    same_peer,
                    style: None,
                    text,
                    query: query.to_string(),
                    peer_types: None,
                },
            ));
        }
    }
    if button.get("callback_game").and_then(Value::as_bool) == Some(true) {
        return Ok(tl::enums::KeyboardButton::Game(
            tl::types::KeyboardButtonGame { style: None, text },
        ));
    }
    if let Some(url) = field("web_app_url") {
        return Ok(tl::enums::KeyboardButton::WebView(
            tl::types::KeyboardButtonWebView {
                style: None,
                text,
                url: url.to_string(),
            },
        ));
    }
    Err(config_err(format!("unsupported inline button {button}")))
}

/// A login-URL button: `{"url", "forward_text", "request_write_access",
/// "bot_id", "bot_access_hash"}`. Without `bot_id` the bot to log in with
/// is the account itself.
fn login_url_button(login: &Value, text: String) -> PyResult<tl::enums::KeyboardButton> {
    let url = login
        .get("url")
        .and_then(Value::as_str)
        .ok_or_else(|| config_err("a login_url button needs its url"))?;
    let bot = match login.get("bot_id").and_then(Value::as_i64) {
        Some(user_id) => tl::enums::InputUser::User(tl::types::InputUser {
            user_id,
            access_hash: login
                .get("bot_access_hash")
                .and_then(Value::as_i64)
                .unwrap_or(0),
        }),
        None => tl::enums::InputUser::UserSelf,
    };
    Ok(tl::enums::KeyboardButton::InputKeyboardButtonUrlAuth(
        tl::types::InputKeyboardButtonUrlAuth {
            request_write_access: login
                .get("request_write_access")
                .and_then(Value::as_bool)
                .unwrap_or(false),
            style: None,
            text,
            fwd_text: login
                .get("forward_text")
                .and_then(Value::as_str)
                .map(str::to_string),
            url: url.to_string(),
            bot,
        },
    ))
}

fn callback_button(text: String, data: Vec<u8>) -> tl::enums::KeyboardButton {
    tl::enums::KeyboardButton::Callback(tl::types::KeyboardButtonCallback {
        requires_password: false,
        style: None,
        text,
        data,
    })
}

fn reply_button(button: &Value, text: String) -> PyResult<tl::enums::KeyboardButton> {
    let flag = |name: &str| button.get(name).and_then(Value::as_bool).unwrap_or(false);
    Ok(if flag("request_contact") {
        tl::enums::KeyboardButton::RequestPhone(tl::types::KeyboardButtonRequestPhone {
            style: None,
            text,
        })
    } else if flag("request_location") {
        tl::enums::KeyboardButton::RequestGeoLocation(tl::types::KeyboardButtonRequestGeoLocation {
            style: None,
            text,
        })
    } else if let Some(url) = button.get("web_app_url").and_then(Value::as_str) {
        tl::enums::KeyboardButton::SimpleWebView(tl::types::KeyboardButtonSimpleWebView {
            style: None,
            text,
            url: url.to_string(),
        })
    } else {
        tl::enums::KeyboardButton::Button(tl::types::KeyboardButton { style: None, text })
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_inline_button_kind_decodes() {
        let json = r#"{"type": "inline", "rows": [[
            {"text": "a", "callback_data": "x"},
            {"text": "b", "callback_data_b64": "_wA"},
            {"text": "c", "url": "https://x"},
            {"text": "d", "user_id": 42, "access_hash": 7},
            {"text": "e", "switch_inline_query_current_chat": "q"},
            {"text": "f", "callback_game": true},
            {"text": "g", "web_app_url": "https://app"},
            {"text": "h", "login_url": {"url": "https://l", "forward_text": "fw",
                "request_write_access": true, "bot_id": 9, "bot_access_hash": 3}},
            {"text": "i", "login_url": {"url": "https://l"}}
        ]]}"#;
        let Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(markup)) =
            reply_markup_from_json(Some(json)).unwrap()
        else {
            panic!("not an inline markup");
        };
        let tl::enums::KeyboardButtonRow::Row(row) = &markup.rows[0];
        assert_eq!(row.buttons.len(), 9);
        assert!(matches!(
            &row.buttons[1],
            tl::enums::KeyboardButton::Callback(b) if b.data == [0xff, 0x00]
        ));
        assert!(matches!(
            &row.buttons[4],
            tl::enums::KeyboardButton::SwitchInline(b) if b.same_peer
        ));
        assert!(matches!(
            &row.buttons[7],
            tl::enums::KeyboardButton::InputKeyboardButtonUrlAuth(b)
                if b.request_write_access
                    && b.fwd_text.as_deref() == Some("fw")
                    && matches!(&b.bot, tl::enums::InputUser::User(u) if u.user_id == 9 && u.access_hash == 3)
        ));
        assert!(matches!(
            &row.buttons[8],
            tl::enums::KeyboardButton::InputKeyboardButtonUrlAuth(b)
                if !b.request_write_access && b.fwd_text.is_none()
                    && matches!(b.bot, tl::enums::InputUser::UserSelf)
        ));
    }

    /// A button the core cannot represent is an error: silently dropping
    /// the keyboard would strip it from edited messages.
    #[test]
    fn unsupported_buttons_are_errors() {
        let json = r#"{"type": "inline", "rows": [[{"text": "idle"}]]}"#;
        assert!(reply_markup_from_json(Some(json)).is_err());
        assert!(reply_markup_from_json(Some(r#"{"type": "carousel"}"#)).is_err());
    }

    #[test]
    fn reply_keyboards_decode() {
        let json = r#"{"type": "reply", "rows": [[{"text": "hi"},
            {"text": "loc", "request_location": true}]], "resize": true}"#;
        let Some(tl::enums::ReplyMarkup::ReplyKeyboardMarkup(markup)) =
            reply_markup_from_json(Some(json)).unwrap()
        else {
            panic!("not a reply keyboard");
        };
        assert!(markup.resize && !markup.single_use);
        let tl::enums::KeyboardButtonRow::Row(row) = &markup.rows[0];
        assert!(matches!(
            &row.buttons[1],
            tl::enums::KeyboardButton::RequestGeoLocation(_)
        ));
    }
}
