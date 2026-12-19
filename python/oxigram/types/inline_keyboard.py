"""Inline keyboards: Pyrogram's ``InlineKeyboardMarkup`` and its buttons."""

from __future__ import annotations

import base64
from collections.abc import Sequence
from typing import Any

from .object import Object


class WebAppInfo(Object):
    """A Web App a button opens."""

    def __init__(self, url: str) -> None:
        self.url = url


class CallbackGame(Object):
    """Placeholder marking a button that launches the message's game."""


class LoginUrl(Object):
    """A login-URL button's target: Telegram logs the user in to ``url`` as
    the bot ``bot_username`` (the client's own bot by default).
    ``button_id`` is set on buttons of received messages."""

    def __init__(
        self,
        url: str,
        forward_text: str | None = None,
        bot_username: str | None = None,
        request_write_access: bool | None = None,
        button_id: int | None = None,
    ) -> None:
        self.url = url
        self.forward_text = forward_text
        self.bot_username = bot_username
        self.request_write_access = request_write_access
        self.button_id = button_id

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> LoginUrl:
        return cls(
            url=data.get("url", ""),
            forward_text=data.get("forward_text"),
            button_id=data.get("button_id"),
        )

    def _to_native(self) -> dict[str, Any]:
        """The login fields the core needs; the client adds the bot's id."""
        login: dict[str, Any] = {"url": self.url}
        if self.forward_text is not None:
            login["forward_text"] = self.forward_text
        if self.request_write_access:
            login["request_write_access"] = True
        if self.bot_username:
            login["bot_username"] = self.bot_username
        return login


class CopyTextButton(Object):
    """What a ``copy_text`` button copies to the clipboard."""

    def __init__(self, text: str) -> None:
        self.text = text


class SwitchInlineQueryChosenChat(Object):
    """An inline-mode button that lets the user pick a chat (of the kinds
    allowed) and starts the bot's inline query there with ``query``."""

    def __init__(
        self,
        query: str = "",
        allow_user_chats: bool | None = None,
        allow_bot_chats: bool | None = None,
        allow_group_chats: bool | None = None,
        allow_channel_chats: bool | None = None,
    ) -> None:
        self.query = query
        self.allow_user_chats = allow_user_chats
        self.allow_bot_chats = allow_bot_chats
        self.allow_group_chats = allow_group_chats
        self.allow_channel_chats = allow_channel_chats

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> SwitchInlineQueryChosenChat:
        return cls(
            query=data.get("query", ""),
            allow_user_chats=data.get("allow_user_chats"),
            allow_bot_chats=data.get("allow_bot_chats"),
            allow_group_chats=data.get("allow_group_chats"),
            allow_channel_chats=data.get("allow_channel_chats"),
        )

    def _to_native(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "allow_user_chats": bool(self.allow_user_chats),
            "allow_bot_chats": bool(self.allow_bot_chats),
            "allow_group_chats": bool(self.allow_group_chats),
            "allow_channel_chats": bool(self.allow_channel_chats),
        }


class InlineKeyboardButton(Object):
    """One button of an inline keyboard; exactly one of the optional fields
    says what pressing it does.

    Past Pyrogram 2.0.106 (keyword-only): ``copy_text`` copies a text, and
    ``switch_inline_query_chosen_chat`` starts an inline query in a chat the
    user picks. On received buttons, such a button also carries its query
    as ``switch_inline_query``, as Pyrogram read it."""

    def __init__(
        self,
        text: str,
        callback_data: str | bytes | None = None,
        url: str | None = None,
        web_app: WebAppInfo | None = None,
        login_url: LoginUrl | None = None,
        user_id: int | None = None,
        switch_inline_query: str | None = None,
        switch_inline_query_current_chat: str | None = None,
        callback_game: CallbackGame | None = None,
        *,
        copy_text: CopyTextButton | None = None,
        switch_inline_query_chosen_chat: SwitchInlineQueryChosenChat | None = None,
    ) -> None:
        self.text = text
        self.callback_data = callback_data
        self.url = url
        self.web_app = web_app
        self.login_url = login_url
        self.user_id = user_id
        self.switch_inline_query = switch_inline_query
        self.switch_inline_query_current_chat = switch_inline_query_current_chat
        self.callback_game = callback_game
        self.copy_text = copy_text
        self.switch_inline_query_chosen_chat = switch_inline_query_chosen_chat

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> InlineKeyboardButton:
        callback_data: str | bytes | None = data.get("callback_data")
        if "callback_data_b64" in data:
            callback_data = _b64decode(data["callback_data_b64"])
        url = data.get("url")
        return cls(
            text=data.get("text", ""),
            callback_data=callback_data,
            url=url,
            web_app=WebAppInfo(data["web_app_url"]) if "web_app_url" in data else None,
            user_id=data.get("user_id"),
            switch_inline_query=data.get("switch_inline_query"),
            switch_inline_query_current_chat=data.get("switch_inline_query_current_chat"),
            callback_game=CallbackGame() if data.get("callback_game") else None,
            login_url=LoginUrl._from_dict(data["login_url"]) if "login_url" in data else None,
            copy_text=CopyTextButton(data["copy_text"]) if "copy_text" in data else None,
            switch_inline_query_chosen_chat=(
                SwitchInlineQueryChosenChat._from_dict(data["switch_inline_query_chosen_chat"])
                if "switch_inline_query_chosen_chat" in data
                else None
            ),
        )

    def _to_native(self) -> dict[str, Any]:
        """The button as the core's markup JSON. ``user_id`` and
        ``login_url`` buttons still need their user's access hash, which
        the client adds."""
        button: dict[str, Any] = {"text": self.text}
        if isinstance(self.callback_data, bytes):
            button["callback_data_b64"] = _b64encode(self.callback_data)
        elif self.callback_data is not None:
            button["callback_data"] = self.callback_data
        elif self.url is not None:
            button["url"] = self.url
        elif self.login_url is not None:
            button["login_url"] = self.login_url._to_native()
        elif self.user_id is not None:
            button["user_id"] = self.user_id
        elif self.switch_inline_query_chosen_chat is not None:
            chosen = self.switch_inline_query_chosen_chat._to_native()
            button["switch_inline_query_chosen_chat"] = chosen
        elif self.switch_inline_query is not None:
            button["switch_inline_query"] = self.switch_inline_query
        elif self.switch_inline_query_current_chat is not None:
            button["switch_inline_query_current_chat"] = self.switch_inline_query_current_chat
        elif self.callback_game is not None:
            button["callback_game"] = True
        elif self.web_app is not None:
            button["web_app_url"] = self.web_app.url
        elif self.copy_text is not None:
            button["copy_text"] = self.copy_text.text
        else:
            raise ValueError(f"inline button {self.text!r} does nothing: give it an action")
        return button

    def __repr__(self) -> str:
        return f"InlineKeyboardButton(text={self.text!r})"


class InlineKeyboardMarkup(Object):
    """An inline keyboard attached to a message: rows of
    :class:`InlineKeyboardButton`."""

    def __init__(self, inline_keyboard: Sequence[Sequence[InlineKeyboardButton]]) -> None:
        self.inline_keyboard = [list(row) for row in inline_keyboard]

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> InlineKeyboardMarkup:
        return cls(
            [
                [InlineKeyboardButton._from_dict(button) for button in row]
                for row in data.get("inline_keyboard", [])
            ]
        )

    def _to_native(self) -> dict[str, Any]:
        return {
            "type": "inline",
            "rows": [[button._to_native() for button in row] for row in self.inline_keyboard],
        }

    def __repr__(self) -> str:
        return f"InlineKeyboardMarkup(rows={len(self.inline_keyboard)})"


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


__all__ = [
    "CallbackGame",
    "CopyTextButton",
    "InlineKeyboardButton",
    "InlineKeyboardMarkup",
    "LoginUrl",
    "SwitchInlineQueryChosenChat",
    "WebAppInfo",
]
