"""Bot settings: command lists and their scopes, menu buttons, game high
scores and web app answers."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .inline_keyboard import WebAppInfo
from .object import Object

if TYPE_CHECKING:
    from .user import User


class BotCommand(Object):
    """A command in the bot's menu: ``/command`` and what it does."""

    def __init__(self, command: str, description: str) -> None:
        self.command = command
        self.description = description

    def _to_dict(self) -> dict[str, str]:
        return {"command": self.command, "description": self.description}

    def __repr__(self) -> str:
        return f"BotCommand(command={self.command!r}, description={self.description!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, BotCommand) and (self.command, self.description) == (
            other.command,
            other.description,
        )

    __hash__ = None  # type: ignore[assignment]


class BotCommandScope(Object):
    """Where a command list applies; ``type`` names the scope."""

    def __init__(self, type: str) -> None:
        self.type = type

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type}

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"


class BotCommandScopeDefault(BotCommandScope):
    """Every chat with no narrower command list."""

    def __init__(self) -> None:
        super().__init__("default")


class BotCommandScopeAllPrivateChats(BotCommandScope):
    """Every private chat."""

    def __init__(self) -> None:
        super().__init__("all_private_chats")


class BotCommandScopeAllGroupChats(BotCommandScope):
    """Every group and supergroup."""

    def __init__(self) -> None:
        super().__init__("all_group_chats")


class BotCommandScopeAllChatAdministrators(BotCommandScope):
    """The administrators of every group and supergroup."""

    def __init__(self) -> None:
        super().__init__("all_chat_administrators")


class BotCommandScopeChat(BotCommandScope):
    """One chat."""

    def __init__(self, chat_id: int | str) -> None:
        super().__init__("chat")
        self.chat_id = chat_id

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type, "chat_id": await client._resolve_chat_id(self.chat_id)}


class BotCommandScopeChatAdministrators(BotCommandScope):
    """The administrators of one group or supergroup."""

    def __init__(self, chat_id: int | str) -> None:
        super().__init__("chat_administrators")
        self.chat_id = chat_id

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type, "chat_id": await client._resolve_chat_id(self.chat_id)}


class BotCommandScopeChatMember(BotCommandScope):
    """One member of one group or supergroup."""

    def __init__(self, chat_id: int | str, user_id: int | str) -> None:
        super().__init__("chat_member")
        self.chat_id = chat_id
        self.user_id = user_id

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {
            "type": self.type,
            "chat_id": await client._resolve_chat_id(self.chat_id),
            "user_id": await client._resolve_chat_id(self.user_id),
        }


class MenuButton(Object):
    """The button next to the message box in a bot's chat; ``type`` names
    the kind."""

    def __init__(self, type: str) -> None:
        self.type = type

    def _to_dict(self) -> dict[str, Any]:
        return {"type": self.type}

    @staticmethod
    def _from_dict(data: dict[str, Any]) -> MenuButton:
        if data.get("type") == "commands":
            return MenuButtonCommands()
        if data.get("type") == "web_app":
            return MenuButtonWebApp(data.get("text") or "", WebAppInfo(data.get("url") or ""))
        return MenuButtonDefault()

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"


class MenuButtonCommands(MenuButton):
    """Opens the bot's command list."""

    def __init__(self) -> None:
        super().__init__("commands")


class MenuButtonDefault(MenuButton):
    """Whatever Telegram shows by default."""

    def __init__(self) -> None:
        super().__init__("default")


class MenuButtonWebApp(MenuButton):
    """Opens a Web App."""

    def __init__(self, text: str, web_app: WebAppInfo) -> None:
        super().__init__("web_app")
        self.text = text
        self.web_app = web_app

    def _to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "text": self.text, "url": self.web_app.url}

    def __repr__(self) -> str:
        return f"MenuButtonWebApp(text={self.text!r}, url={self.web_app.url!r})"


class GameHighScore(Object):
    """One row of a game's high score table."""

    def __init__(self, *, user: User, score: int, position: int | None = None) -> None:
        self.user = user
        self.score = score
        self.position = position

    def __repr__(self) -> str:
        return f"GameHighScore(user={self.user!r}, score={self.score!r})"


class SentWebAppMessage(Object):
    """The message a web app answer sent."""

    def __init__(self, *, inline_message_id: str | None = None) -> None:
        self.inline_message_id = inline_message_id

    def __repr__(self) -> str:
        return f"SentWebAppMessage(inline_message_id={self.inline_message_id!r})"
