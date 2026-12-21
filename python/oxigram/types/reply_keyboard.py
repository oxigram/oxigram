"""Reply keyboards: Pyrogram's ``ReplyKeyboardMarkup``, ``KeyboardButton``,
``ReplyKeyboardRemove`` and ``ForceReply``."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .._compat import is_legacy
from .chat import ChatPrivileges
from .inline_keyboard import InlineKeyboardMarkup, WebAppInfo, _add_style
from .object import Object


class KeyboardButtonRequestUsers(Object):
    """What a ``request_users`` button of a reply keyboard asks for.

    Pressing the button lets the user pick up to ``max_quantity`` users, and
    the choice comes back to the bot as a message whose ``users_shared``
    carries this ``request_id``. New past Pyrogram 2.0.106.

    Attributes:
        request_id (int): An id you choose, to tell which button the shared
            users came from.
        user_is_bot (bool): ``True`` to allow only bots, ``False`` to allow
            only users that aren't bots, ``None`` for either.
        user_is_premium (bool): ``True`` to allow only Premium users,
            ``False`` to allow only users without Premium, ``None`` for
            either.
        max_quantity (int): How many users the user may pick at most.
        request_name (bool): Also share the picked users' names. Only read
            when sending; on received buttons it is ``None``.
        request_username (bool): Also share their usernames. Only read when
            sending; on received buttons it is ``None``.
        request_photo (bool): Also share their profile photos. Only read when
            sending; on received buttons it is ``None``.
    """

    def __init__(
        self,
        request_id: int,
        user_is_bot: bool | None = None,
        user_is_premium: bool | None = None,
        max_quantity: int = 1,
        request_name: bool | None = None,
        request_username: bool | None = None,
        request_photo: bool | None = None,
    ) -> None:
        self.request_id = request_id
        self.user_is_bot = user_is_bot
        self.user_is_premium = user_is_premium
        self.max_quantity = max_quantity
        self.request_name = request_name
        self.request_username = request_username
        self.request_photo = request_photo

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButtonRequestUsers:
        return cls(
            request_id=data["request_id"],
            user_is_bot=data.get("user_is_bot"),
            user_is_premium=data.get("user_is_premium"),
            max_quantity=data.get("max_quantity") or 1,
        )

    def _to_native(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "user_is_bot": self.user_is_bot,
            "user_is_premium": self.user_is_premium,
            "max_quantity": self.max_quantity,
            "request_name": bool(self.request_name),
            "request_username": bool(self.request_username),
            "request_photo": bool(self.request_photo),
        }


class KeyboardButtonRequestChat(Object):
    """What a ``request_chat`` button of a reply keyboard asks for.

    Pressing the button lets the user pick a group (or a channel, with
    ``chat_is_channel``) matching the conditions given, and the choice comes
    back to the bot as a message whose ``chat_shared`` carries this
    ``request_id``. Conditions left as ``None`` don't restrict the choice.
    New past Pyrogram 2.0.106.

    Attributes:
        request_id (int): An id you choose, to tell which button the shared
            chat came from.
        chat_is_channel (bool): Ask for a channel instead of a group.
        chat_is_forum (bool): ``True`` to allow only forum supergroups,
            ``False`` to allow only groups that aren't forums. Ignored for
            channels.
        chat_has_username (bool): ``True`` to allow only chats with a public
            username, ``False`` to allow only chats without one.
        chat_is_created (bool): Allow only chats the user created.
        user_administrator_rights (ChatPrivileges): The administrator rights
            the user must have in the chat.
        bot_administrator_rights (ChatPrivileges): The administrator rights
            the bot must have in the chat.
        bot_is_member (bool): Allow only groups the bot is a member of.
            Ignored for channels.
        request_title (bool): Also share the chat's title. Only read when
            sending; on received buttons it is ``None``.
        request_username (bool): Also share the chat's username. Only read
            when sending; on received buttons it is ``None``.
        request_photo (bool): Also share the chat's photo. Only read when
            sending; on received buttons it is ``None``.
    """

    def __init__(
        self,
        request_id: int,
        chat_is_channel: bool = False,
        chat_is_forum: bool | None = None,
        chat_has_username: bool | None = None,
        chat_is_created: bool | None = None,
        user_administrator_rights: ChatPrivileges | None = None,
        bot_administrator_rights: ChatPrivileges | None = None,
        bot_is_member: bool | None = None,
        request_title: bool | None = None,
        request_username: bool | None = None,
        request_photo: bool | None = None,
    ) -> None:
        self.request_id = request_id
        self.chat_is_channel = chat_is_channel
        self.chat_is_forum = chat_is_forum
        self.chat_has_username = chat_has_username
        self.chat_is_created = chat_is_created
        self.user_administrator_rights = user_administrator_rights
        self.bot_administrator_rights = bot_administrator_rights
        self.bot_is_member = bot_is_member
        self.request_title = request_title
        self.request_username = request_username
        self.request_photo = request_photo

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButtonRequestChat:
        return cls(
            request_id=data["request_id"],
            chat_is_channel=bool(data.get("chat_is_channel")),
            chat_is_forum=data.get("chat_is_forum"),
            chat_has_username=data.get("chat_has_username"),
            chat_is_created=data.get("chat_is_created"),
            user_administrator_rights=ChatPrivileges._from_dict(
                data.get("user_administrator_rights")
            ),
            bot_administrator_rights=ChatPrivileges._from_dict(
                data.get("bot_administrator_rights")
            ),
            bot_is_member=data.get("bot_is_member"),
        )

    def _to_native(self) -> dict[str, Any]:
        def rights(privileges: ChatPrivileges | None) -> dict[str, bool] | None:
            return privileges._to_dict() if privileges is not None else None

        return {
            "request_id": self.request_id,
            "chat_is_channel": bool(self.chat_is_channel),
            "chat_is_forum": self.chat_is_forum,
            "chat_has_username": self.chat_has_username,
            "chat_is_created": bool(self.chat_is_created),
            "user_administrator_rights": rights(self.user_administrator_rights),
            "bot_administrator_rights": rights(self.bot_administrator_rights),
            "bot_is_member": bool(self.bot_is_member),
            "request_title": bool(self.request_title),
            "request_username": bool(self.request_username),
            "request_photo": bool(self.request_photo),
        }


class KeyboardButtonRequestManagedBot(Object):
    """What a ``request_managed_bot`` button of a reply keyboard asks for.

    Pressing the button asks the user to create a bot that the bot sending
    the keyboard will manage; the new bot comes back as a message whose
    ``managed_bot_created`` is set. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        request_id (int): An id you choose, unique within the message.
        suggested_name (str): A name to suggest for the new bot. ``None`` for
            none.
        suggested_username (str): A username to suggest for the new bot ending
            in ``bot``. ``None`` for none.
    """

    def __init__(
        self,
        request_id: int,
        suggested_name: str | None = None,
        suggested_username: str | None = None,
    ) -> None:
        self.request_id = request_id
        self.suggested_name = suggested_name
        self.suggested_username = suggested_username

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButtonRequestManagedBot:
        return cls(
            request_id=data["request_id"],
            suggested_name=data.get("suggested_name"),
            suggested_username=data.get("suggested_username"),
        )

    def _to_native(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "suggested_name": self.suggested_name,
            "suggested_username": self.suggested_username,
        }


class KeyboardButton(Object):
    """One button of a reply keyboard.

    Pressing a plain button sends its text as a message. Give at most one of
    the other arguments to make it do something else; if several are given,
    only the first in this order is sent: ``request_contact``,
    ``request_location``, ``web_app``, ``request_users``, ``request_chat``,
    ``request_managed_bot``. ``style`` and ``icon_custom_emoji_id`` change
    only how the button looks. ``request_users``, ``request_chat``,
    ``request_managed_bot``, ``style`` and ``icon_custom_emoji_id`` are new
    past Pyrogram 2.0.106 and keyword-only.

    Attributes:
        text (str): The label on the button, and the text sent when it's
            pressed as a plain button.
        request_contact (bool): Send the user's phone number as a contact,
            after they confirm.
        request_location (bool): Send the user's current location, after
            they confirm.
        web_app (WebAppInfo): A Web App to open.
        request_users (KeyboardButtonRequestUsers): Let the user pick users
            to share with the bot.
        request_chat (KeyboardButtonRequestChat): Let the user pick a chat to
            share with the bot.
        request_managed_bot (KeyboardButtonRequestManagedBot): Ask the user to
            create a bot for the bot to manage. Private chats only.
        style (str): The button's color: ``"primary"`` (blue), ``"danger"``
            (red) or ``"success"`` (green). ``None`` for the app's own style.
        icon_custom_emoji_id (str): The id of a custom emoji shown before the
            button's text. ``None`` for none.
    """

    def __init__(
        self,
        text: str,
        request_contact: bool | None = None,
        request_location: bool | None = None,
        web_app: WebAppInfo | None = None,
        *,
        request_users: KeyboardButtonRequestUsers | None = None,
        request_chat: KeyboardButtonRequestChat | None = None,
        request_managed_bot: KeyboardButtonRequestManagedBot | None = None,
        style: str | None = None,
        icon_custom_emoji_id: str | None = None,
    ) -> None:
        self.text = text
        self.request_contact = request_contact
        self.request_location = request_location
        self.web_app = web_app
        self.request_users = request_users
        self.request_chat = request_chat
        self.request_managed_bot = request_managed_bot
        self.style = style
        self.icon_custom_emoji_id = icon_custom_emoji_id

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButton:
        users, chat = data.get("request_users"), data.get("request_chat")
        managed_bot = data.get("request_managed_bot")
        return cls(
            text=data.get("text", ""),
            request_contact=data.get("request_contact"),
            request_location=data.get("request_location"),
            web_app=WebAppInfo(data["web_app_url"]) if "web_app_url" in data else None,
            request_users=KeyboardButtonRequestUsers._from_dict(users) if users else None,
            request_chat=KeyboardButtonRequestChat._from_dict(chat) if chat else None,
            request_managed_bot=(
                KeyboardButtonRequestManagedBot._from_dict(managed_bot) if managed_bot else None
            ),
            style=data.get("style"),
            icon_custom_emoji_id=data.get("icon_custom_emoji_id"),
        )

    def _to_native(self) -> dict[str, Any]:
        button: dict[str, Any] = {"text": self.text}
        if self.request_contact:
            button["request_contact"] = True
        elif self.request_location:
            button["request_location"] = True
        elif self.web_app is not None:
            button["web_app_url"] = self.web_app.url
        elif self.request_users is not None:
            button["request_users"] = self.request_users._to_native()
        elif self.request_chat is not None:
            button["request_chat"] = self.request_chat._to_native()
        elif self.request_managed_bot is not None:
            button["request_managed_bot"] = self.request_managed_bot._to_native()
        _add_style(button, self.style, self.icon_custom_emoji_id)
        return button

    def __repr__(self) -> str:
        return f"KeyboardButton(text={self.text!r})"


class ReplyKeyboardMarkup(Object):
    """A custom keyboard shown in place of the user's own keyboard.

    Pass it as ``reply_markup`` when sending a message. Rows hold
    :class:`KeyboardButton` objects or plain strings (a string is a button
    that sends its text).

    Attributes:
        keyboard (list[list[KeyboardButton | str]]): The rows of buttons, top
            to bottom. Any sequence of sequences is accepted and stored as
            lists; received keyboards hold :class:`KeyboardButton` objects.
            Under the ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram
            2.0.106, a received plain button is its text, a ``str``.
        is_persistent (bool): Keep the keyboard shown when the user's own
            keyboard is hidden.
        resize_keyboard (bool): Fit the keyboard's height to its buttons
            instead of making it as tall as the user's own keyboard.
        one_time_keyboard (bool): Hide the keyboard once a button is pressed.
        selective (bool): Show the keyboard only to the users the message
            mentions, and to the sender of the message it replies to.
        placeholder (str): The text shown in the input field while the
            keyboard is open.
        force_reply (bool): Also show the reply interface, as if the user
            tapped "Reply" on the message. New past Pyrogram 2.0.106, and
            keyword-only.

    Example:
        ```python
        from oxigram.types import KeyboardButton, ReplyKeyboardMarkup

        markup = ReplyKeyboardMarkup(
            [
                ["Help", "Settings"],
                [KeyboardButton("Share my location", request_location=True)],
            ],
            resize_keyboard=True,
        )
        await app.send_message(chat_id, "Choose an option", reply_markup=markup)
        ```
    """

    def __init__(
        self,
        keyboard: Sequence[Sequence[KeyboardButton | str]],
        is_persistent: bool | None = None,
        resize_keyboard: bool | None = None,
        one_time_keyboard: bool | None = None,
        selective: bool | None = None,
        placeholder: str | None = None,
        *,
        force_reply: bool | None = None,
    ) -> None:
        self.keyboard = [list(row) for row in keyboard]
        self.is_persistent = is_persistent
        self.resize_keyboard = resize_keyboard
        self.one_time_keyboard = one_time_keyboard
        self.selective = selective
        self.placeholder = placeholder
        self.force_reply = force_reply

    @classmethod
    def _from_dict(cls, data: dict[str, Any], legacy: bool = False) -> ReplyKeyboardMarkup:
        def button(value: dict[str, Any]) -> KeyboardButton | str:
            parsed = KeyboardButton._from_dict(value)
            if legacy and _is_plain(parsed):
                # Pyrogram 2.0.106 gave a plain button as its text
                return parsed.text
            return parsed

        return cls(
            keyboard=[[button(value) for value in row] for row in data.get("keyboard", [])],
            is_persistent=data.get("is_persistent"),
            resize_keyboard=data.get("resize_keyboard"),
            one_time_keyboard=data.get("one_time_keyboard"),
            selective=data.get("selective"),
            placeholder=data.get("placeholder"),
            force_reply=data.get("force_reply"),
        )

    def _to_native(self) -> dict[str, Any]:
        def button(value: KeyboardButton | str) -> dict[str, Any]:
            return (KeyboardButton(value) if isinstance(value, str) else value)._to_native()

        markup: dict[str, Any] = {
            "type": "reply",
            "rows": [[button(value) for value in row] for row in self.keyboard],
            "persistent": bool(self.is_persistent),
            "resize": bool(self.resize_keyboard),
            "single_use": bool(self.one_time_keyboard),
            "selective": bool(self.selective),
            "placeholder": self.placeholder,
        }
        if self.force_reply:
            markup["force_reply"] = True
        return markup


def _is_plain(button: KeyboardButton) -> bool:
    """Whether pressing ``button`` only sends its text."""
    return not (
        button.request_contact
        or button.request_location
        or button.web_app is not None
        or button.request_users is not None
        or button.request_chat is not None
        or button.request_managed_bot is not None
    )


class ReplyKeyboardRemove(Object):
    """An instruction to remove the custom keyboard a previous message set.

    Attributes:
        selective (bool): Remove it only for the users the message mentions,
            and for the sender of the message it replies to.
    """

    def __init__(self, selective: bool | None = None) -> None:
        self.selective = selective

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ReplyKeyboardRemove:
        return cls(selective=data.get("selective"))

    def _to_native(self) -> dict[str, Any]:
        return {"type": "remove", "selective": bool(self.selective)}


class ForceReply(Object):
    """An instruction to show the reply interface, as if the user tapped "Reply".

    Attributes:
        selective (bool): Show it only to the users the message mentions,
            and to the sender of the message it replies to.
        placeholder (str): The text shown in the input field while replying.
    """

    def __init__(self, selective: bool | None = None, placeholder: str | None = None) -> None:
        self.selective = selective
        self.placeholder = placeholder

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ForceReply:
        return cls(selective=data.get("selective"), placeholder=data.get("placeholder"))

    def _to_native(self) -> dict[str, Any]:
        return {
            "type": "force_reply",
            "selective": bool(self.selective),
            "placeholder": self.placeholder,
        }


ReplyMarkup = InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | ForceReply


def reply_markup_from_dict(data: dict[str, Any] | None, client: Any = None) -> ReplyMarkup | None:
    """A message's schema ``reply_markup`` as the matching Pyrogram type, as
    ``client`` (when it is a shim's) would have seen it."""
    if data is None:
        return None
    kind = data.get("type")
    if kind == "inline":
        return InlineKeyboardMarkup._from_dict(data)
    if kind == "reply":
        return ReplyKeyboardMarkup._from_dict(data, is_legacy(client))
    if kind == "remove":
        return ReplyKeyboardRemove._from_dict(data)
    if kind == "force_reply":
        return ForceReply._from_dict(data)
    return None


__all__ = [
    "ForceReply",
    "KeyboardButton",
    "KeyboardButtonRequestChat",
    "KeyboardButtonRequestManagedBot",
    "KeyboardButtonRequestUsers",
    "ReplyKeyboardMarkup",
    "ReplyKeyboardRemove",
    "ReplyMarkup",
]
