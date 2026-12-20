//! Bot commands, command scopes and menu buttons, from and to the forms the
//! Python layer's `BotCommand`, `BotCommandScope*` and `MenuButton*` types
//! use (their Pyrogram `type` values).

use grammers_tl_types as tl;
use serde::Deserialize;
use serde_json::{Value, json};

use crate::client::bridge::{CoreResult, flag};
use crate::client::context::Ctx;

/// A bot command scope, by its Pyrogram `type`.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum CommandScopeArg {
    Default,
    AllPrivateChats,
    AllGroupChats,
    AllChatAdministrators,
    Chat { chat_id: i64 },
    ChatAdministrators { chat_id: i64 },
    ChatMember { chat_id: i64, user_id: i64 },
}

/// One bot command.
#[derive(Deserialize)]
pub(crate) struct BotCommandArg {
    #[serde(default)]
    command: String,
    #[serde(default)]
    description: String,
    /// Whether the command is sent as an ephemeral message.
    #[serde(default, deserialize_with = "flag")]
    is_ephemeral: bool,
}

impl BotCommandArg {
    pub(crate) fn into_tl(self) -> tl::enums::BotCommand {
        tl::enums::BotCommand::Command(tl::types::BotCommand {
            ephemeral: self.is_ephemeral,
            command: self.command,
            description: self.description,
        })
    }
}

/// The wire scope, resolving the chats it names.
pub(crate) async fn command_scope(
    ctx: &Ctx,
    scope: CommandScopeArg,
) -> CoreResult<tl::enums::BotCommandScope> {
    use tl::enums::BotCommandScope as S;
    Ok(match scope {
        CommandScopeArg::Default => S::Default,
        CommandScopeArg::AllPrivateChats => S::Users,
        CommandScopeArg::AllGroupChats => S::Chats,
        CommandScopeArg::AllChatAdministrators => S::ChatAdmins,
        CommandScopeArg::Chat { chat_id } => S::Peer(tl::types::BotCommandScopePeer {
            peer: ctx.peer_ref(chat_id).await?.into(),
        }),
        CommandScopeArg::ChatAdministrators { chat_id } => {
            S::PeerAdmins(tl::types::BotCommandScopePeerAdmins {
                peer: ctx.peer_ref(chat_id).await?.into(),
            })
        }
        CommandScopeArg::ChatMember { chat_id, user_id } => {
            S::PeerUser(tl::types::BotCommandScopePeerUser {
                peer: ctx.peer_ref(chat_id).await?.into(),
                user_id: ctx.peer_ref(user_id).await?.into(),
            })
        }
    })
}

/// A menu button, by its Pyrogram `type`.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum MenuButtonArg {
    Default,
    Commands,
    WebApp {
        #[serde(default)]
        text: String,
        #[serde(default)]
        url: String,
    },
}

/// The wire menu button.
pub(crate) fn menu_button(button: MenuButtonArg) -> tl::enums::BotMenuButton {
    match button {
        MenuButtonArg::Default => tl::enums::BotMenuButton::Default,
        MenuButtonArg::Commands => tl::enums::BotMenuButton::Commands,
        MenuButtonArg::WebApp { text, url } => {
            tl::enums::BotMenuButton::Button(tl::types::BotMenuButton { text, url })
        }
    }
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
            let arg = serde_json::from_value(button.clone()).unwrap();
            assert_eq!(menu_button_json(&menu_button(arg)), button);
        }
        assert!(serde_json::from_value::<MenuButtonArg>(json!({"type": "nope"})).is_err());
    }
}
