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

use crate::client::admin::admin_rights_from_privileges;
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
            force_reply: false,
            rows: rows(&value, inline_button, |buttons| {
                tl::enums::KeyboardInlineButtonRow::Row(tl::types::KeyboardInlineButtonRow {
                    buttons,
                })
            })?,
        }),
        Some("reply") => {
            tl::enums::ReplyMarkup::ReplyKeyboardMarkup(tl::types::ReplyKeyboardMarkup {
                resize: flag("resize"),
                single_use: flag("single_use"),
                selective: flag("selective"),
                persistent: flag("persistent"),
                force_reply: false,
                rows: rows(&value, reply_button, |buttons| {
                    tl::enums::KeyboardButtonRow::Row(tl::types::KeyboardButtonRow { buttons })
                })?,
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

/// The keyboard's `rows`, each button decoded by `button` and each row
/// wrapped by `wrap` (inline and reply keyboards use different row types).
fn rows<B, R>(
    markup: &Value,
    button: fn(&Value, String) -> PyResult<B>,
    wrap: fn(Vec<B>) -> R,
) -> PyResult<Vec<R>> {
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
            Ok(wrap(buttons))
        })
        .collect()
}

fn inline_button(button: &Value, text: String) -> PyResult<tl::enums::KeyboardInlineButton> {
    Ok(tl::enums::KeyboardInlineButton::Button(
        tl::types::KeyboardInlineButton {
            style: None,
            text,
            r#type: inline_button_type(button)?,
        },
    ))
}

fn inline_button_type(button: &Value) -> PyResult<tl::enums::InlineButtonType> {
    use tl::enums::InlineButtonType as T;
    let field = |name: &str| button.get(name).and_then(Value::as_str);
    if let Some(data) = field("callback_data") {
        return Ok(callback_type(data.as_bytes().to_vec()));
    }
    // Binary callback data, URL-safe base64 without padding.
    if let Some(encoded) = field("callback_data_b64") {
        let data = b64_urlsafe_decode(encoded)
            .ok_or_else(|| config_err("invalid base64 callback data"))?;
        return Ok(callback_type(data));
    }
    if let Some(url) = field("url") {
        return Ok(T::Url(tl::types::InlineButtonTypeUrl {
            url: url.to_string(),
        }));
    }
    if let Some(login) = button.get("login_url") {
        return login_url_type(login);
    }
    if let Some(user_id) = button.get("user_id").and_then(Value::as_i64) {
        let access_hash = button
            .get("access_hash")
            .and_then(Value::as_i64)
            .unwrap_or(0);
        return Ok(T::InputInlineButtonTypeUserProfile(
            tl::types::InputInlineButtonTypeUserProfile {
                user_id: tl::enums::InputUser::User(tl::types::InputUser {
                    user_id,
                    access_hash,
                }),
            },
        ));
    }
    if let Some(chosen) = button.get("switch_inline_query_chosen_chat") {
        return Ok(T::SwitchInline(tl::types::InlineButtonTypeSwitchInline {
            same_peer: false,
            query: chosen
                .get("query")
                .and_then(Value::as_str)
                .unwrap_or_default()
                .to_string(),
            peer_types: Some(chosen_chat_peer_types(chosen)),
        }));
    }
    if let Some(text) = field("copy_text") {
        return Ok(T::Copy(tl::types::InlineButtonTypeCopy {
            copy_text: text.to_string(),
        }));
    }
    for (name, same_peer) in [
        ("switch_inline_query", false),
        ("switch_inline_query_current_chat", true),
    ] {
        if let Some(query) = field(name) {
            return Ok(T::SwitchInline(tl::types::InlineButtonTypeSwitchInline {
                same_peer,
                query: query.to_string(),
                peer_types: None,
            }));
        }
    }
    if button.get("callback_game").and_then(Value::as_bool) == Some(true) {
        return Ok(T::Game);
    }
    if let Some(url) = field("web_app_url") {
        return Ok(T::WebView(tl::types::InlineButtonTypeWebView {
            url: url.to_string(),
        }));
    }
    Err(config_err(format!("unsupported inline button {button}")))
}

/// The chats a `switch_inline_query_chosen_chat` button lets the user pick
/// (`allow_user_chats`, `allow_bot_chats`, `allow_group_chats`,
/// `allow_channel_chats`).
fn chosen_chat_peer_types(chosen: &Value) -> Vec<tl::enums::InlineQueryPeerType> {
    use tl::enums::InlineQueryPeerType as P;
    let allowed = |name: &str| chosen.get(name).and_then(Value::as_bool).unwrap_or(false);
    let mut types = Vec::new();
    if allowed("allow_user_chats") {
        types.push(P::Pm);
    }
    if allowed("allow_bot_chats") {
        types.push(P::BotPm);
    }
    if allowed("allow_group_chats") {
        types.extend([P::Chat, P::Megagroup]);
    }
    if allowed("allow_channel_chats") {
        types.push(P::Broadcast);
    }
    types
}

/// A login-URL button: `{"url", "forward_text", "request_write_access",
/// "bot_id", "bot_access_hash"}`. Without `bot_id` the bot to log in with
/// is the account itself.
fn login_url_type(login: &Value) -> PyResult<tl::enums::InlineButtonType> {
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
    Ok(tl::enums::InlineButtonType::InputInlineButtonTypeUrlAuth(
        tl::types::InputInlineButtonTypeUrlAuth {
            request_write_access: login
                .get("request_write_access")
                .and_then(Value::as_bool)
                .unwrap_or(false),
            fwd_text: login
                .get("forward_text")
                .and_then(Value::as_str)
                .map(str::to_string),
            url: url.to_string(),
            bot: Some(bot),
        },
    ))
}

fn callback_type(data: Vec<u8>) -> tl::enums::InlineButtonType {
    tl::enums::InlineButtonType::Callback(tl::types::InlineButtonTypeCallback {
        requires_password: false,
        data,
    })
}

fn reply_button(button: &Value, text: String) -> PyResult<tl::enums::KeyboardButton> {
    let flag = |name: &str| button.get(name).and_then(Value::as_bool).unwrap_or(false);
    let r#type = if flag("request_contact") {
        tl::enums::ButtonType::RequestPhone
    } else if flag("request_location") {
        tl::enums::ButtonType::RequestGeoLocation
    } else if let Some(url) = button.get("web_app_url").and_then(Value::as_str) {
        tl::enums::ButtonType::SimpleWebView(tl::types::ButtonTypeSimpleWebView {
            url: url.to_string(),
        })
    } else if let Some(request) = button.get("request_users") {
        request_peer_type(request, users_peer_type(request))?
    } else if let Some(request) = button.get("request_chat") {
        request_peer_type(request, chat_peer_type(request))?
    } else {
        tl::enums::ButtonType::Default
    };
    Ok(tl::enums::KeyboardButton::Button(
        tl::types::KeyboardButton {
            style: None,
            text,
            r#type,
        },
    ))
}

/// A peer-request button (`request_users` / `request_chat`, the Bot API's
/// fields) asking for `peer_type`.
fn request_peer_type(
    request: &Value,
    peer_type: tl::enums::RequestPeerType,
) -> PyResult<tl::enums::ButtonType> {
    let flag = |name: &str| request.get(name).and_then(Value::as_bool).unwrap_or(false);
    let button_id = request
        .get("request_id")
        .and_then(Value::as_i64)
        .ok_or_else(|| config_err("a peer-request button needs its request_id"))?;
    Ok(tl::enums::ButtonType::InputButtonTypeRequestPeer(
        tl::types::InputButtonTypeRequestPeer {
            name_requested: flag("request_name") || flag("request_title"),
            username_requested: flag("request_username"),
            photo_requested: flag("request_photo"),
            button_id: button_id as i32,
            peer_type,
            max_quantity: request
                .get("max_quantity")
                .and_then(Value::as_i64)
                .unwrap_or(1) as i32,
        },
    ))
}

fn users_peer_type(request: &Value) -> tl::enums::RequestPeerType {
    let optional = |name: &str| request.get(name).and_then(Value::as_bool);
    tl::enums::RequestPeerType::User(tl::types::RequestPeerTypeUser {
        bot: optional("user_is_bot"),
        premium: optional("user_is_premium"),
    })
}

fn chat_peer_type(request: &Value) -> tl::enums::RequestPeerType {
    let optional = |name: &str| request.get(name).and_then(Value::as_bool);
    let flag = |name: &str| optional(name).unwrap_or(false);
    let rights = |name: &str| {
        request
            .get(name)
            .filter(|value| value.is_object())
            .and_then(|privileges| serde_json::from_value(privileges.clone()).ok())
            .map(|privileges| {
                tl::enums::ChatAdminRights::Rights(admin_rights_from_privileges(&privileges))
            })
    };
    if flag("chat_is_channel") {
        tl::enums::RequestPeerType::Broadcast(tl::types::RequestPeerTypeBroadcast {
            creator: flag("chat_is_created"),
            has_username: optional("chat_has_username"),
            user_admin_rights: rights("user_administrator_rights"),
            bot_admin_rights: rights("bot_administrator_rights"),
        })
    } else {
        tl::enums::RequestPeerType::Chat(tl::types::RequestPeerTypeChat {
            creator: flag("chat_is_created"),
            bot_participant: flag("bot_is_member"),
            has_username: optional("chat_has_username"),
            forum: optional("chat_is_forum"),
            user_admin_rights: rights("user_administrator_rights"),
            bot_admin_rights: rights("bot_administrator_rights"),
        })
    }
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
            {"text": "i", "login_url": {"url": "https://l"}},
            {"text": "j", "copy_text": "code"},
            {"text": "k", "switch_inline_query_chosen_chat": {"query": "q",
                "allow_user_chats": true, "allow_group_chats": true}}
        ]]}"#;
        let Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(markup)) =
            reply_markup_from_json(Some(json)).unwrap()
        else {
            panic!("not an inline markup");
        };
        let tl::enums::KeyboardInlineButtonRow::Row(row) = &markup.rows[0];
        let types: Vec<_> = row
            .buttons
            .iter()
            .map(|tl::enums::KeyboardInlineButton::Button(b)| &b.r#type)
            .collect();
        assert_eq!(types.len(), 11);
        assert!(matches!(types[9], T::Copy(b) if b.copy_text == "code"));
        assert!(matches!(
            types[10],
            T::SwitchInline(b) if !b.same_peer && b.query == "q"
                && b.peer_types.as_ref().is_some_and(|types| types.len() == 3)
        ));
        use tl::enums::InlineButtonType as T;
        assert!(matches!(types[1], T::Callback(b) if b.data == [0xff, 0x00]));
        assert!(matches!(types[4], T::SwitchInline(b) if b.same_peer));
        assert!(matches!(types[5], T::Game));
        assert!(matches!(
            types[7],
            T::InputInlineButtonTypeUrlAuth(b)
                if b.request_write_access
                    && b.fwd_text.as_deref() == Some("fw")
                    && matches!(&b.bot, Some(tl::enums::InputUser::User(u)) if u.user_id == 9 && u.access_hash == 3)
        ));
        assert!(matches!(
            types[8],
            T::InputInlineButtonTypeUrlAuth(b)
                if !b.request_write_access && b.fwd_text.is_none()
                    && matches!(b.bot, Some(tl::enums::InputUser::UserSelf))
        ));
    }

    #[test]
    fn peer_request_buttons_decode() {
        let json = r#"{"type": "reply", "rows": [[
            {"text": "pick", "request_users": {"request_id": 4, "max_quantity": 3,
                "user_is_bot": false, "request_username": true}},
            {"text": "chan", "request_chat": {"request_id": 5, "chat_is_channel": true,
                "user_administrator_rights": {"can_post_messages": true}}}
        ]]}"#;
        let Some(tl::enums::ReplyMarkup::ReplyKeyboardMarkup(markup)) =
            reply_markup_from_json(Some(json)).unwrap()
        else {
            panic!("not a reply keyboard");
        };
        let tl::enums::KeyboardButtonRow::Row(row) = &markup.rows[0];
        let types: Vec<_> = row
            .buttons
            .iter()
            .map(|tl::enums::KeyboardButton::Button(b)| &b.r#type)
            .collect();
        use tl::enums::ButtonType as T;
        assert!(matches!(
            types[0],
            T::InputButtonTypeRequestPeer(b)
                if b.button_id == 4 && b.max_quantity == 3 && b.username_requested
                    && !b.name_requested
                    && matches!(&b.peer_type,
                        tl::enums::RequestPeerType::User(u) if u.bot == Some(false))
        ));
        assert!(matches!(
            types[1],
            T::InputButtonTypeRequestPeer(b)
                if matches!(&b.peer_type, tl::enums::RequestPeerType::Broadcast(c)
                    if matches!(&c.user_admin_rights,
                        Some(tl::enums::ChatAdminRights::Rights(r)) if r.post_messages))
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
        let tl::enums::KeyboardButton::Button(button) = &row.buttons[1];
        assert!(matches!(
            button.r#type,
            tl::enums::ButtonType::RequestGeoLocation
        ));
    }
}
