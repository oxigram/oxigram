//! Reply markups as the Python layer passes them: inline keyboards, reply
//! keyboards, keyboard removal and force-reply. Anything the core cannot
//! represent is an error, never a silently dropped keyboard.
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
use serde::Deserialize;
use serde_json::Value;

use crate::client::admin::{admin_rights_from_privileges, Privileges};
use crate::client::bridge::{config_err, flag, Arg};
use crate::file_id::b64_urlsafe_decode;

/// A reply markup, by its `type`.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum ReplyMarkupArg {
    Inline {
        rows: Vec<Vec<InlineButtonArg>>,
    },
    Reply {
        rows: Vec<Vec<ReplyButtonArg>>,
        #[serde(default, deserialize_with = "flag")]
        resize: bool,
        #[serde(default, deserialize_with = "flag")]
        single_use: bool,
        #[serde(default, deserialize_with = "flag")]
        selective: bool,
        #[serde(default, deserialize_with = "flag")]
        persistent: bool,
        #[serde(default)]
        placeholder: Option<String>,
    },
    Remove {
        #[serde(default, deserialize_with = "flag")]
        selective: bool,
    },
    ForceReply {
        #[serde(default, deserialize_with = "flag")]
        selective: bool,
        #[serde(default)]
        placeholder: Option<String>,
    },
}

/// The markup a send or edit carries; `None` when the call has none.
pub(crate) fn tl_reply_markup(
    markup: Option<Arg<ReplyMarkupArg>>,
) -> PyResult<Option<tl::enums::ReplyMarkup>> {
    markup.map(|Arg(markup)| markup.into_tl()).transpose()
}

/// A markup nested in a larger argument (null for none).
pub(crate) fn reply_markup_from_value(value: &Value) -> PyResult<Option<tl::enums::ReplyMarkup>> {
    if value.is_null() {
        return Ok(None);
    }
    let markup = ReplyMarkupArg::deserialize(value)
        .map_err(|e| config_err(format!("invalid reply markup: {e}")))?;
    tl_reply_markup(Some(Arg(markup)))
}

impl ReplyMarkupArg {
    fn into_tl(self) -> PyResult<tl::enums::ReplyMarkup> {
        use tl::enums::ReplyMarkup as M;
        Ok(match self {
            Self::Inline { rows } => M::ReplyInlineMarkup(tl::types::ReplyInlineMarkup {
                force_reply: false,
                rows: rows
                    .into_iter()
                    .map(|row| {
                        let buttons = row
                            .into_iter()
                            .map(InlineButtonArg::into_tl)
                            .collect::<PyResult<_>>()?;
                        Ok(tl::enums::KeyboardInlineButtonRow::Row(
                            tl::types::KeyboardInlineButtonRow { buttons },
                        ))
                    })
                    .collect::<PyResult<_>>()?,
            }),
            Self::Reply {
                rows,
                resize,
                single_use,
                selective,
                persistent,
                placeholder,
            } => M::ReplyKeyboardMarkup(tl::types::ReplyKeyboardMarkup {
                resize,
                single_use,
                selective,
                persistent,
                force_reply: false,
                rows: rows
                    .into_iter()
                    .map(|row| {
                        let buttons = row
                            .into_iter()
                            .map(ReplyButtonArg::into_tl)
                            .collect::<PyResult<_>>()?;
                        Ok(tl::enums::KeyboardButtonRow::Row(
                            tl::types::KeyboardButtonRow { buttons },
                        ))
                    })
                    .collect::<PyResult<_>>()?,
                placeholder,
            }),
            Self::Remove { selective } => {
                M::ReplyKeyboardHide(tl::types::ReplyKeyboardHide { selective })
            }
            Self::ForceReply {
                selective,
                placeholder,
            } => M::ReplyKeyboardForceReply(tl::types::ReplyKeyboardForceReply {
                single_use: false,
                selective,
                placeholder,
            }),
        })
    }
}

/// An inline keyboard button: its text and the one field that says what it
/// does (the first of them present wins, in the order `into_tl` checks).
#[derive(Deserialize)]
pub(crate) struct InlineButtonArg {
    text: String,
    #[serde(default)]
    callback_data: Option<String>,
    /// Binary callback data, URL-safe base64 without padding.
    #[serde(default)]
    callback_data_b64: Option<String>,
    #[serde(default)]
    url: Option<String>,
    #[serde(default)]
    login_url: Option<LoginUrlArg>,
    #[serde(default)]
    user_id: Option<i64>,
    #[serde(default)]
    access_hash: Option<i64>,
    #[serde(default)]
    switch_inline_query_chosen_chat: Option<ChosenChatArg>,
    #[serde(default)]
    copy_text: Option<String>,
    #[serde(default)]
    switch_inline_query: Option<String>,
    #[serde(default)]
    switch_inline_query_current_chat: Option<String>,
    #[serde(default, deserialize_with = "flag")]
    callback_game: bool,
    #[serde(default)]
    web_app_url: Option<String>,
}

/// A login-URL button. Without `bot_id` the bot to log in with is the
/// account itself.
#[derive(Deserialize)]
struct LoginUrlArg {
    url: String,
    #[serde(default)]
    forward_text: Option<String>,
    #[serde(default, deserialize_with = "flag")]
    request_write_access: bool,
    #[serde(default)]
    bot_id: Option<i64>,
    #[serde(default)]
    bot_access_hash: Option<i64>,
}

/// The chats a `switch_inline_query_chosen_chat` button lets the user pick.
#[derive(Deserialize)]
struct ChosenChatArg {
    #[serde(default)]
    query: Option<String>,
    #[serde(default, deserialize_with = "flag")]
    allow_user_chats: bool,
    #[serde(default, deserialize_with = "flag")]
    allow_bot_chats: bool,
    #[serde(default, deserialize_with = "flag")]
    allow_group_chats: bool,
    #[serde(default, deserialize_with = "flag")]
    allow_channel_chats: bool,
}

impl ChosenChatArg {
    fn peer_types(&self) -> Vec<tl::enums::InlineQueryPeerType> {
        use tl::enums::InlineQueryPeerType as P;
        let mut types = Vec::new();
        if self.allow_user_chats {
            types.push(P::Pm);
        }
        if self.allow_bot_chats {
            types.push(P::BotPm);
        }
        if self.allow_group_chats {
            types.extend([P::Chat, P::Megagroup]);
        }
        if self.allow_channel_chats {
            types.push(P::Broadcast);
        }
        types
    }
}

impl InlineButtonArg {
    fn into_tl(self) -> PyResult<tl::enums::KeyboardInlineButton> {
        let r#type = self.button_type()?;
        Ok(tl::enums::KeyboardInlineButton::Button(
            tl::types::KeyboardInlineButton {
                style: None,
                text: self.text,
                r#type,
            },
        ))
    }

    fn button_type(&self) -> PyResult<tl::enums::InlineButtonType> {
        use tl::enums::InlineButtonType as T;
        if let Some(data) = &self.callback_data {
            return Ok(callback_type(data.as_bytes().to_vec()));
        }
        if let Some(encoded) = &self.callback_data_b64 {
            let data = b64_urlsafe_decode(encoded)
                .ok_or_else(|| config_err("invalid base64 callback data"))?;
            return Ok(callback_type(data));
        }
        if let Some(url) = &self.url {
            return Ok(T::Url(tl::types::InlineButtonTypeUrl { url: url.clone() }));
        }
        if let Some(login) = &self.login_url {
            return Ok(login.button_type());
        }
        if let Some(user_id) = self.user_id {
            return Ok(T::InputInlineButtonTypeUserProfile(
                tl::types::InputInlineButtonTypeUserProfile {
                    user_id: tl::enums::InputUser::User(tl::types::InputUser {
                        user_id,
                        access_hash: self.access_hash.unwrap_or(0),
                    }),
                },
            ));
        }
        if let Some(chosen) = &self.switch_inline_query_chosen_chat {
            return Ok(T::SwitchInline(tl::types::InlineButtonTypeSwitchInline {
                same_peer: false,
                query: chosen.query.clone().unwrap_or_default(),
                peer_types: Some(chosen.peer_types()),
            }));
        }
        if let Some(text) = &self.copy_text {
            return Ok(T::Copy(tl::types::InlineButtonTypeCopy {
                copy_text: text.clone(),
            }));
        }
        for (query, same_peer) in [
            (&self.switch_inline_query, false),
            (&self.switch_inline_query_current_chat, true),
        ] {
            if let Some(query) = query {
                return Ok(T::SwitchInline(tl::types::InlineButtonTypeSwitchInline {
                    same_peer,
                    query: query.clone(),
                    peer_types: None,
                }));
            }
        }
        if self.callback_game {
            return Ok(T::Game);
        }
        if let Some(url) = &self.web_app_url {
            return Ok(T::WebView(tl::types::InlineButtonTypeWebView {
                url: url.clone(),
            }));
        }
        Err(config_err(format!(
            "unsupported inline button {:?}: it does nothing",
            self.text
        )))
    }
}

impl LoginUrlArg {
    fn button_type(&self) -> tl::enums::InlineButtonType {
        let bot = match self.bot_id {
            Some(user_id) => tl::enums::InputUser::User(tl::types::InputUser {
                user_id,
                access_hash: self.bot_access_hash.unwrap_or(0),
            }),
            None => tl::enums::InputUser::UserSelf,
        };
        tl::enums::InlineButtonType::InputInlineButtonTypeUrlAuth(
            tl::types::InputInlineButtonTypeUrlAuth {
                request_write_access: self.request_write_access,
                fwd_text: self.forward_text.clone(),
                url: self.url.clone(),
                bot: Some(bot),
            },
        )
    }
}

fn callback_type(data: Vec<u8>) -> tl::enums::InlineButtonType {
    tl::enums::InlineButtonType::Callback(tl::types::InlineButtonTypeCallback {
        requires_password: false,
        data,
    })
}

/// A reply keyboard button: its text and what it requests, if anything.
#[derive(Deserialize)]
pub(crate) struct ReplyButtonArg {
    text: String,
    #[serde(default, deserialize_with = "flag")]
    request_contact: bool,
    #[serde(default, deserialize_with = "flag")]
    request_location: bool,
    #[serde(default)]
    web_app_url: Option<String>,
    #[serde(default)]
    request_users: Option<PeerRequestArg>,
    #[serde(default)]
    request_chat: Option<PeerRequestArg>,
}

impl ReplyButtonArg {
    fn into_tl(self) -> PyResult<tl::enums::KeyboardButton> {
        let r#type = if self.request_contact {
            tl::enums::ButtonType::RequestPhone
        } else if self.request_location {
            tl::enums::ButtonType::RequestGeoLocation
        } else if let Some(url) = self.web_app_url {
            tl::enums::ButtonType::SimpleWebView(tl::types::ButtonTypeSimpleWebView { url })
        } else if let Some(request) = &self.request_users {
            request.button_type(request.users_peer_type())
        } else if let Some(request) = &self.request_chat {
            request.button_type(request.chat_peer_type())
        } else {
            tl::enums::ButtonType::Default
        };
        Ok(tl::enums::KeyboardButton::Button(
            tl::types::KeyboardButton {
                style: None,
                text: self.text,
                r#type,
            },
        ))
    }
}

/// A peer-request button's request (`request_users` / `request_chat`, the
/// Bot API's fields).
#[derive(Deserialize)]
struct PeerRequestArg {
    request_id: i32,
    #[serde(default, deserialize_with = "flag")]
    request_name: bool,
    #[serde(default, deserialize_with = "flag")]
    request_title: bool,
    #[serde(default, deserialize_with = "flag")]
    request_username: bool,
    #[serde(default, deserialize_with = "flag")]
    request_photo: bool,
    #[serde(default)]
    max_quantity: Option<i32>,
    #[serde(default)]
    user_is_bot: Option<bool>,
    #[serde(default)]
    user_is_premium: Option<bool>,
    #[serde(default, deserialize_with = "flag")]
    chat_is_channel: bool,
    #[serde(default, deserialize_with = "flag")]
    chat_is_created: bool,
    #[serde(default, deserialize_with = "flag")]
    bot_is_member: bool,
    #[serde(default)]
    chat_has_username: Option<bool>,
    #[serde(default)]
    chat_is_forum: Option<bool>,
    #[serde(default)]
    user_administrator_rights: Option<Privileges>,
    #[serde(default)]
    bot_administrator_rights: Option<Privileges>,
}

impl PeerRequestArg {
    /// The button asking for `peer_type`.
    fn button_type(&self, peer_type: tl::enums::RequestPeerType) -> tl::enums::ButtonType {
        tl::enums::ButtonType::InputButtonTypeRequestPeer(tl::types::InputButtonTypeRequestPeer {
            name_requested: self.request_name || self.request_title,
            username_requested: self.request_username,
            photo_requested: self.request_photo,
            button_id: self.request_id,
            peer_type,
            max_quantity: self.max_quantity.unwrap_or(1),
        })
    }

    fn users_peer_type(&self) -> tl::enums::RequestPeerType {
        tl::enums::RequestPeerType::User(tl::types::RequestPeerTypeUser {
            bot: self.user_is_bot,
            premium: self.user_is_premium,
        })
    }

    fn chat_peer_type(&self) -> tl::enums::RequestPeerType {
        let rights = |privileges: &Option<Privileges>| {
            privileges.as_ref().map(|privileges| {
                tl::enums::ChatAdminRights::Rights(admin_rights_from_privileges(privileges))
            })
        };
        if self.chat_is_channel {
            tl::enums::RequestPeerType::Broadcast(tl::types::RequestPeerTypeBroadcast {
                creator: self.chat_is_created,
                has_username: self.chat_has_username,
                user_admin_rights: rights(&self.user_administrator_rights),
                bot_admin_rights: rights(&self.bot_administrator_rights),
            })
        } else {
            tl::enums::RequestPeerType::Chat(tl::types::RequestPeerTypeChat {
                creator: self.chat_is_created,
                bot_participant: self.bot_is_member,
                has_username: self.chat_has_username,
                forum: self.chat_is_forum,
                user_admin_rights: rights(&self.user_administrator_rights),
                bot_admin_rights: rights(&self.bot_administrator_rights),
            })
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn decode(json: &str) -> Result<Option<tl::enums::ReplyMarkup>, String> {
        let value: Value = serde_json::from_str(json).map_err(|e| e.to_string())?;
        reply_markup_from_value(&value).map_err(|e| e.to_string())
    }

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
        let Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(markup)) = decode(json).unwrap() else {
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
        let Some(tl::enums::ReplyMarkup::ReplyKeyboardMarkup(markup)) = decode(json).unwrap()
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
        assert!(decode(json).is_err());
        assert!(decode(r#"{"type": "carousel"}"#).is_err());
    }

    #[test]
    fn reply_keyboards_decode() {
        let json = r#"{"type": "reply", "rows": [[{"text": "hi"},
            {"text": "loc", "request_location": true}]], "resize": true}"#;
        let Some(tl::enums::ReplyMarkup::ReplyKeyboardMarkup(markup)) = decode(json).unwrap()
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
