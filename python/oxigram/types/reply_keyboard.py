"""Reply keyboards: Pyrogram's ``ReplyKeyboardMarkup``, ``KeyboardButton``,
``ReplyKeyboardRemove`` and ``ForceReply``."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Union

from .chat import ChatPrivileges
from .inline_keyboard import InlineKeyboardMarkup, WebAppInfo
from .object import Object


class KeyboardButtonRequestUsers(Object):
    """A ``request_users`` button: the user picks up to ``max_quantity``
    users (bots or not, Premium or not, when given), and the choice comes
    back as ``Message.users_shared`` with this ``request_id``; the
    ``request_*`` flags ask for their names, usernames and photos."""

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
    """A ``request_chat`` button: the user picks a group (or a channel,
    with ``chat_is_channel``) matching the conditions given, and the choice
    comes back as ``Message.chat_shared`` with this ``request_id``. The
    administrator rights are the ones the user and the bot must have."""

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


class KeyboardButton(Object):
    """One button of a reply keyboard; pressing it sends its text, or the
    user's contact or location when asked to. Past Pyrogram 2.0.106
    (keyword-only), it can ask the user to pick users (``request_users``)
    or a chat (``request_chat``)."""

    def __init__(
        self,
        text: str,
        request_contact: bool | None = None,
        request_location: bool | None = None,
        web_app: WebAppInfo | None = None,
        *,
        request_users: KeyboardButtonRequestUsers | None = None,
        request_chat: KeyboardButtonRequestChat | None = None,
    ) -> None:
        self.text = text
        self.request_contact = request_contact
        self.request_location = request_location
        self.web_app = web_app
        self.request_users = request_users
        self.request_chat = request_chat

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButton:
        users, chat = data.get("request_users"), data.get("request_chat")
        return cls(
            text=data.get("text", ""),
            request_contact=data.get("request_contact"),
            request_location=data.get("request_location"),
            web_app=WebAppInfo(data["web_app_url"]) if "web_app_url" in data else None,
            request_users=KeyboardButtonRequestUsers._from_dict(users) if users else None,
            request_chat=KeyboardButtonRequestChat._from_dict(chat) if chat else None,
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
        return button

    def __repr__(self) -> str:
        return f"KeyboardButton(text={self.text!r})"


class ReplyKeyboardMarkup(Object):
    """A custom keyboard replacing the user's; rows hold
    :class:`KeyboardButton` objects or plain strings."""

    def __init__(
        self,
        keyboard: Sequence[Sequence[KeyboardButton | str]],
        is_persistent: bool | None = None,
        resize_keyboard: bool | None = None,
        one_time_keyboard: bool | None = None,
        selective: bool | None = None,
        placeholder: str | None = None,
    ) -> None:
        self.keyboard = [list(row) for row in keyboard]
        self.is_persistent = is_persistent
        self.resize_keyboard = resize_keyboard
        self.one_time_keyboard = one_time_keyboard
        self.selective = selective
        self.placeholder = placeholder

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ReplyKeyboardMarkup:
        return cls(
            keyboard=[
                [KeyboardButton._from_dict(button) for button in row]
                for row in data.get("keyboard", [])
            ],
            is_persistent=data.get("is_persistent"),
            resize_keyboard=data.get("resize_keyboard"),
            one_time_keyboard=data.get("one_time_keyboard"),
            selective=data.get("selective"),
            placeholder=data.get("placeholder"),
        )

    def _to_native(self) -> dict[str, Any]:
        def button(value: KeyboardButton | str) -> dict[str, Any]:
            return (KeyboardButton(value) if isinstance(value, str) else value)._to_native()

        return {
            "type": "reply",
            "rows": [[button(value) for value in row] for row in self.keyboard],
            "persistent": bool(self.is_persistent),
            "resize": bool(self.resize_keyboard),
            "single_use": bool(self.one_time_keyboard),
            "selective": bool(self.selective),
            "placeholder": self.placeholder,
        }


class ReplyKeyboardRemove(Object):
    """Removes the custom keyboard a previous message set."""

    def __init__(self, selective: bool | None = None) -> None:
        self.selective = selective

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ReplyKeyboardRemove:
        return cls(selective=data.get("selective"))

    def _to_native(self) -> dict[str, Any]:
        return {"type": "remove", "selective": bool(self.selective)}


class ForceReply(Object):
    """Shows the reply interface, as if the user tapped "Reply"."""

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


ReplyMarkup = Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply]


def reply_markup_from_dict(data: dict[str, Any] | None) -> ReplyMarkup | None:
    """A message's schema ``reply_markup`` as the matching Pyrogram type."""
    if data is None:
        return None
    kind = data.get("type")
    if kind == "inline":
        return InlineKeyboardMarkup._from_dict(data)
    if kind == "reply":
        return ReplyKeyboardMarkup._from_dict(data)
    if kind == "remove":
        return ReplyKeyboardRemove._from_dict(data)
    if kind == "force_reply":
        return ForceReply._from_dict(data)
    return None


__all__ = [
    "ForceReply",
    "KeyboardButton",
    "KeyboardButtonRequestChat",
    "KeyboardButtonRequestUsers",
    "ReplyKeyboardMarkup",
    "ReplyKeyboardRemove",
    "ReplyMarkup",
]
