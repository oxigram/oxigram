"""Reply keyboards: Pyrogram's ``ReplyKeyboardMarkup``, ``KeyboardButton``,
``ReplyKeyboardRemove`` and ``ForceReply``."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Union

from .inline_keyboard import InlineKeyboardMarkup, WebAppInfo
from .object import Object


class KeyboardButton(Object):
    """One button of a reply keyboard; pressing it sends its text, or the
    user's contact or location when asked to."""

    def __init__(
        self,
        text: str,
        request_contact: bool | None = None,
        request_location: bool | None = None,
        web_app: WebAppInfo | None = None,
    ) -> None:
        self.text = text
        self.request_contact = request_contact
        self.request_location = request_location
        self.web_app = web_app

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> KeyboardButton:
        return cls(
            text=data.get("text", ""),
            request_contact=data.get("request_contact"),
            request_location=data.get("request_location"),
            web_app=WebAppInfo(data["web_app_url"]) if "web_app_url" in data else None,
        )

    def _to_native(self) -> dict[str, Any]:
        button: dict[str, Any] = {"text": self.text}
        if self.request_contact:
            button["request_contact"] = True
        elif self.request_location:
            button["request_location"] = True
        elif self.web_app is not None:
            button["web_app_url"] = self.web_app.url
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
    "ReplyKeyboardMarkup",
    "ReplyKeyboardRemove",
    "ReplyMarkup",
]
