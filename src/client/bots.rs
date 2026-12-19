//! Bot command scopes and menu buttons, from and to the JSON the Python
//! layer's `BotCommandScope*` and `MenuButton*` types use (their Pyrogram
//! `type` values).

use grammers_tl_types as tl;
use serde_json::{json, Value};

use crate::client::bridge::{err_payload, CoreResult};
use crate::client::context::Ctx;

/// The wire scope of `{"type", "chat_id"?, "user_id"?}`.
pub(crate) async fn command_scope(
    ctx: &Ctx,
    scope: &Value,
) -> CoreResult<tl::enums::BotCommandScope> {
    let id = |key: &str| {
        scope[key]
            .as_i64()
            .ok_or_else(|| err_payload("config", format!("the command scope needs a {key}")))
    };
    use tl::enums::BotCommandScope as S;
    Ok(match scope["type"].as_str().unwrap_or("default") {
        "default" => S::Default,
        "all_private_chats" => S::Users,
        "all_group_chats" => S::Chats,
        "all_chat_administrators" => S::ChatAdmins,
        "chat" => S::Peer(tl::types::BotCommandScopePeer {
            peer: ctx.peer_ref(id("chat_id")?).await?.into(),
        }),
        "chat_administrators" => S::PeerAdmins(tl::types::BotCommandScopePeerAdmins {
            peer: ctx.peer_ref(id("chat_id")?).await?.into(),
        }),
        "chat_member" => S::PeerUser(tl::types::BotCommandScopePeerUser {
            peer: ctx.peer_ref(id("chat_id")?).await?.into(),
            user_id: ctx.peer_ref(id("user_id")?).await?.into(),
        }),
        other => {
            return Err(err_payload(
                "config",
                format!("unknown bot command scope {other:?}"),
            ))
        }
    })
}

/// The wire menu button of `{"type", "text"?, "url"?}`.
pub(crate) fn menu_button(button: &Value) -> CoreResult<tl::enums::BotMenuButton> {
    Ok(match button["type"].as_str().unwrap_or("default") {
        "default" => tl::enums::BotMenuButton::Default,
        "commands" => tl::enums::BotMenuButton::Commands,
        "web_app" => tl::enums::BotMenuButton::Button(tl::types::BotMenuButton {
            text: button["text"].as_str().unwrap_or_default().to_string(),
            url: button["url"].as_str().unwrap_or_default().to_string(),
        }),
        other => {
            return Err(err_payload(
                "config",
                format!("unknown menu button {other:?}"),
            ))
        }
    })
}

/// A wire menu button as `{"type", "text"?, "url"?}`.
pub(crate) fn menu_button_json(button: &tl::enums::BotMenuButton) -> Value {
    match button {
        tl::enums::BotMenuButton::Default => json!({"type": "default"}),
        tl::enums::BotMenuButton::Commands => json!({"type": "commands"}),
        tl::enums::BotMenuButton::Button(button) => {
            json!({"type": "web_app", "text": button.text, "url": button.url})
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn menu_buttons_round_trip() {
        for button in [
            json!({"type": "default"}),
            json!({"type": "commands"}),
            json!({"type": "web_app", "text": "Open", "url": "https://x"}),
        ] {
            assert_eq!(menu_button_json(&menu_button(&button).unwrap()), button);
        }
        assert!(menu_button(&json!({"type": "nope"})).is_err());
    }
}
