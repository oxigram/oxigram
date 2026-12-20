"""Bot settings: command lists and their scopes, menu buttons, game high
scores, web app answers, the bot's name and descriptions, managed bots'
access settings, what bots prepare for their Mini Apps, and bots' profile
widgets."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from .inline_keyboard import WebAppInfo
from .object import Object

if TYPE_CHECKING:
    from .user import User


class BotCommand(Object):
    """A command in the bot's command menu: ``/command`` and what it does.

    Pass a list of these to :meth:`Client.set_bot_commands`;
    :meth:`Client.get_bot_commands` returns them. Two commands are equal when
    both their ``command`` and ``description`` are.

    Attributes:
        command (str): The command's name, without the leading ``/``.
        description (str): What the command does, shown next to it in the
            menu.
        is_ephemeral (bool): Whether the command is sent as an ephemeral
            message, which only the user and the bot see. New in oxigram, past
            Pyrogram 2.0.106; it doesn't take part in comparisons.
    """

    def __init__(self, command: str, description: str, is_ephemeral: bool = False) -> None:
        self.command = command
        self.description = description
        self.is_ephemeral = is_ephemeral

    def _to_dict(self) -> dict[str, Any]:
        command: dict[str, Any] = {"command": self.command, "description": self.description}
        if self.is_ephemeral:
            command["is_ephemeral"] = True
        return command

    def __repr__(self) -> str:
        return f"BotCommand(command={self.command!r}, description={self.description!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, BotCommand) and (self.command, self.description) == (
            other.command,
            other.description,
        )

    __hash__ = None  # type: ignore[assignment]


class BotCommandScope(Object):
    """Where a bot's command list applies.

    The base class of the ``BotCommandScope*`` classes: pass one of those as
    the ``scope`` of :meth:`Client.set_bot_commands`,
    :meth:`Client.get_bot_commands` or :meth:`Client.delete_bot_commands`.

    Attributes:
        type (str): The scope's kind, such as ``"default"`` or ``"chat"``.
    """

    def __init__(self, type: str) -> None:
        self.type = type

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type}

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"


class BotCommandScopeDefault(BotCommandScope):
    """The scope of every chat that has no narrower command list.

    Attributes:
        type (str): Always ``"default"``.
    """

    def __init__(self) -> None:
        super().__init__("default")


class BotCommandScopeAllPrivateChats(BotCommandScope):
    """The scope of every private chat.

    Attributes:
        type (str): Always ``"all_private_chats"``.
    """

    def __init__(self) -> None:
        super().__init__("all_private_chats")


class BotCommandScopeAllGroupChats(BotCommandScope):
    """The scope of every group and supergroup.

    Attributes:
        type (str): Always ``"all_group_chats"``.
    """

    def __init__(self) -> None:
        super().__init__("all_group_chats")


class BotCommandScopeAllChatAdministrators(BotCommandScope):
    """The scope of the administrators of every group and supergroup.

    Attributes:
        type (str): Always ``"all_chat_administrators"``.
    """

    def __init__(self) -> None:
        super().__init__("all_chat_administrators")


class BotCommandScopeChat(BotCommandScope):
    """The scope of one chat.

    Attributes:
        type (str): Always ``"chat"``.
        chat_id (int | str): The chat: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own chat.
    """

    def __init__(self, chat_id: int | str) -> None:
        super().__init__("chat")
        self.chat_id = chat_id

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type, "chat_id": await client._resolve_chat_id(self.chat_id)}


class BotCommandScopeChatAdministrators(BotCommandScope):
    """The scope of the administrators of one group or supergroup.

    Attributes:
        type (str): Always ``"chat_administrators"``.
        chat_id (int | str): The group or supergroup: a numeric chat id or a
            username (with or without ``@``).
    """

    def __init__(self, chat_id: int | str) -> None:
        super().__init__("chat_administrators")
        self.chat_id = chat_id

    async def _to_dict(self, client: Any) -> dict[str, Any]:
        return {"type": self.type, "chat_id": await client._resolve_chat_id(self.chat_id)}


class BotCommandScopeChatMember(BotCommandScope):
    """The scope of one member of one group or supergroup.

    Attributes:
        type (str): Always ``"chat_member"``.
        chat_id (int | str): The group or supergroup: a numeric chat id or a
            username (with or without ``@``).
        user_id (int | str): The member: a numeric user id or a username
            (with or without ``@``).
    """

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
    """The menu button next to the message box in a private chat with a bot.

    The base class of the ``MenuButton*`` classes: pass one of those to
    :meth:`Client.set_chat_menu_button`; :meth:`Client.get_chat_menu_button`
    returns one.

    Attributes:
        type (str): The button's kind: ``"commands"``, ``"web_app"`` or
            ``"default"``.
    """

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
    """A menu button that opens the bot's command list.

    Attributes:
        type (str): Always ``"commands"``.
    """

    def __init__(self) -> None:
        super().__init__("commands")


class MenuButtonDefault(MenuButton):
    """The menu button Telegram shows by default.

    Attributes:
        type (str): Always ``"default"``.
    """

    def __init__(self) -> None:
        super().__init__("default")


class MenuButtonWebApp(MenuButton):
    """A menu button that opens a Web App.

    Attributes:
        type (str): Always ``"web_app"``.
        text (str): The label on the button.
        web_app (WebAppInfo): The Web App the button opens.
    """

    def __init__(self, text: str, web_app: WebAppInfo) -> None:
        super().__init__("web_app")
        self.text = text
        self.web_app = web_app

    def _to_dict(self) -> dict[str, Any]:
        return {"type": self.type, "text": self.text, "url": self.web_app.url}

    def __repr__(self) -> str:
        return f"MenuButtonWebApp(text={self.text!r}, url={self.web_app.url!r})"


class GameHighScore(Object):
    """One row of a game's high score table.

    :meth:`Client.get_game_high_scores` returns a list of these.

    Attributes:
        user (User): The player.
        score (int): The player's score.
        position (int): The player's place in the table.
    """

    def __init__(self, *, user: User, score: int, position: int | None = None) -> None:
        self.user = user
        self.score = score
        self.position = position

    def __repr__(self) -> str:
        return f"GameHighScore(user={self.user!r}, score={self.score!r})"


class SentWebAppMessage(Object):
    """The message that answering a Web App query sent.

    :meth:`Client.answer_web_app_query` returns it.

    Attributes:
        inline_message_id (str): The id of the inline message that was sent,
            for editing it later; ``None`` when Telegram gives none.
    """

    def __init__(self, *, inline_message_id: str | None = None) -> None:
        self.inline_message_id = inline_message_id

    def __repr__(self) -> str:
        return f"SentWebAppMessage(inline_message_id={self.inline_message_id!r})"


class SentGuestMessage(Object):
    """The message that answering a guest query sent.

    :meth:`Client.answer_guest_query` returns it. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        inline_message_id (str): The id of the inline message that was sent,
            for editing it later with the ``edit_inline_*`` methods.
    """

    def __init__(self, *, inline_message_id: str) -> None:
        self.inline_message_id = inline_message_id

    def __repr__(self) -> str:
        return f"SentGuestMessage(inline_message_id={self.inline_message_id!r})"


class BotName(Object):
    """The bot's name, as :meth:`Client.get_my_name` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The bot's name.
    """

    def __init__(self, *, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return f"BotName(name={self.name!r})"


class BotDescription(Object):
    """The bot's description, shown in an empty chat with the bot, as
    :meth:`Client.get_my_description` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        description (str): The bot's description.
    """

    def __init__(self, *, description: str) -> None:
        self.description = description

    def __repr__(self) -> str:
        return f"BotDescription(description={self.description!r})"


class BotShortDescription(Object):
    """The bot's short description, shown on its profile page and with links
    to the bot, as :meth:`Client.get_my_short_description` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        short_description (str): The bot's short description.
    """

    def __init__(self, *, short_description: str) -> None:
        self.short_description = short_description

    def __repr__(self) -> str:
        return f"BotShortDescription(short_description={self.short_description!r})"


class BotAccessSettings(Object):
    """Who may use a bot, as :meth:`Client.get_managed_bot_access_settings`
    returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        is_access_restricted (bool): Only the users in ``added_users`` (and
            the bot's owner, always) may use the bot.
        added_users (list[User]): The other users who may use the bot while
            access is restricted. ``None`` when there are none.
    """

    def __init__(
        self, *, is_access_restricted: bool, added_users: list[User] | None = None
    ) -> None:
        self.is_access_restricted = is_access_restricted
        self.added_users = added_users

    def __repr__(self) -> str:
        return f"BotAccessSettings(is_access_restricted={self.is_access_restricted!r})"


class PreparedInlineMessage(Object):
    """An inline message stored for a user of the bot's Mini App to send, as
    :meth:`Client.save_prepared_inline_message` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The prepared message's id, which the Mini App passes on.
        expiration_date (datetime): When the prepared message expires and
            can no longer be used, in local time.
    """

    def __init__(self, *, id: str, expiration_date: datetime | None = None) -> None:
        self.id = id
        self.expiration_date = expiration_date

    def __repr__(self) -> str:
        return f"PreparedInlineMessage(id={self.id!r})"


class PreparedKeyboardButton(Object):
    """A keyboard button stored for a user of the bot's Mini App to use, as
    :meth:`Client.save_prepared_keyboard_button` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The prepared button's id, which the Mini App passes on.
    """

    def __init__(self, *, id: str) -> None:
        self.id = id

    def __repr__(self) -> str:
        return f"PreparedKeyboardButton(id={self.id!r})"


class BotProfileWidget(Object):
    """The widget a bot shows instead of its profile page, as
    ``Chat.profile_widget`` carries it.

    The Bot API has no such class: the fields follow TDLib's
    ``botProfileWidget``. The bot sets the data with
    :meth:`Client.set_profile_widget_data` and
    :meth:`Client.set_profile_widget_chat_data`. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        html (str): The widget's HTML code.
        public_data (str): The data the widget shows everyone.
        chat_data (str): The data the widget shows the current account.
        can_send_queries (bool): Whether the widget can send queries to the
            bot.
        can_send_background_queries (bool): Whether the widget can send
            queries to the bot in the background.
    """

    def __init__(
        self,
        *,
        html: str = "",
        public_data: str = "",
        chat_data: str = "",
        can_send_queries: bool = False,
        can_send_background_queries: bool = False,
    ) -> None:
        self.html = html
        self.public_data = public_data
        self.chat_data = chat_data
        self.can_send_queries = can_send_queries
        self.can_send_background_queries = can_send_background_queries

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BotProfileWidget | None:
        if not data:
            return None
        return cls(
            html=data.get("html") or "",
            public_data=data.get("public_data") or "",
            chat_data=data.get("chat_data") or "",
            can_send_queries=bool(data.get("can_send_queries")),
            can_send_background_queries=bool(data.get("can_send_background_queries")),
        )
