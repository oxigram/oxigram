"""Inline keyboards: Pyrogram's ``InlineKeyboardMarkup`` and its buttons."""

from __future__ import annotations

import base64
from collections.abc import Sequence
from typing import Any

from .object import Object


class WebAppInfo(Object):
    """A Web App that a button opens.

    Attributes:
        url (str): The HTTPS address of the Web App.
    """

    def __init__(self, url: str) -> None:
        self.url = url


class CallbackGame(Object):
    """A placeholder marking a button that launches the message's game.

    It holds nothing: pass ``CallbackGame()`` as an
    :class:`InlineKeyboardButton`'s ``callback_game``.
    """


class DisabledButton(Object):
    """A placeholder marking a button that is disabled and does nothing.

    It holds nothing: pass ``DisabledButton()`` as an
    :class:`InlineKeyboardButton`'s ``disabled``. New in oxigram, past
    Pyrogram 2.0.106.
    """


class LoginUrl(Object):
    """The target of a login-URL button.

    Pressing the button opens ``url`` with the user already logged in to the
    site through Telegram, on behalf of the bot ``bot_username`` (the
    client's own bot by default).

    Attributes:
        url (str): The address to open, with the user's login data added.
        forward_text (str): The text the button gets when the message is
            forwarded.
        bot_username (str): The username of the bot that logs the user in,
            when it isn't the client's own bot. Only read when sending; on
            received buttons it is ``None``.
        request_write_access (bool): Also ask the user to let the bot send
            them messages. Only read when sending; on received buttons it is
            ``None``.
        button_id (int): The button's id, set on buttons of received
            messages and ``None`` on buttons you build.
    """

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
    """What a ``copy_text`` button copies to the clipboard.

    Attributes:
        text (str): The text to copy.
    """

    def __init__(self, text: str) -> None:
        self.text = text


class SwitchInlineQueryChosenChat(Object):
    """What a button that starts an inline query in a chat the user picks does.

    Pressing the button lets the user choose a chat of the allowed kinds,
    then opens the bot's inline mode there with ``query`` typed in. Kinds
    left as ``None`` are not allowed.

    Attributes:
        query (str): The query to put in the input field; may be empty.
        allow_user_chats (bool): Let the user pick private chats with users.
        allow_bot_chats (bool): Let the user pick private chats with bots.
        allow_group_chats (bool): Let the user pick groups and supergroups.
        allow_channel_chats (bool): Let the user pick channels.
    """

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
    """One button of an inline keyboard.

    Besides ``text``, give exactly one of the other arguments: it says what
    pressing the button does. If several are given, only the first in this
    order is sent: ``callback_data``, ``url``, ``login_url``, ``user_id``,
    ``switch_inline_query_chosen_chat``, ``switch_inline_query``,
    ``switch_inline_query_current_chat``, ``callback_game``, ``pay``,
    ``web_app``, ``copy_text``, ``disabled``. A button with none of them raises
    ``ValueError`` when the message is sent. ``style`` and
    ``icon_custom_emoji_id`` change only how the button looks, and go with any
    of them.

    ``copy_text``, ``switch_inline_query_chosen_chat``, ``disabled``,
    ``pay``, ``style`` and ``icon_custom_emoji_id`` are new past Pyrogram
    2.0.106 and keyword-only. On received buttons, a
    ``switch_inline_query_chosen_chat`` button also carries its query as
    ``switch_inline_query``, as Pyrogram read it.

    Attributes:
        text (str): The label on the button.
        callback_data (str | bytes): Data sent back to the bot in a
            :class:`~oxigram.types.CallbackQuery` when the button is pressed,
            up to 64 bytes. Bytes are sent as they are; received buttons hold
            ``bytes`` when the data isn't valid UTF-8 text.
        url (str): A link to open.
        web_app (WebAppInfo): A Web App to open.
        login_url (LoginUrl): A site to open with the user logged in to it
            through Telegram.
        user_id (int): A user whose profile the button opens. The user must
            be known to the client, which looks them up when sending.
        switch_inline_query (str): Let the user pick a chat and start the
            bot's inline mode there with this query typed in (may be empty).
        switch_inline_query_current_chat (str): Start the bot's inline mode
            in the current chat with this query typed in (may be empty).
        callback_game (CallbackGame): Launch the game the message carries.
        copy_text (CopyTextButton): Copy a text to the user's clipboard.
        switch_inline_query_chosen_chat (SwitchInlineQueryChosenChat): Let
            the user pick a chat, of the kinds it allows, and start the bot's
            inline mode there.
        disabled (DisabledButton): Show the button disabled: pressing it does
            nothing.
        pay (bool): Pay the invoice the message carries
            (:meth:`Client.send_invoice`). It must be the keyboard's first
            button.
        style (str): The button's color: ``"primary"`` (blue), ``"danger"``
            (red) or ``"success"`` (green). ``None`` for the app's own style.
        icon_custom_emoji_id (str): The id of a custom emoji shown before the
            button's text. ``None`` for none.

    Example:
        ```python
        from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

        buttons = [
            InlineKeyboardButton("Yes", callback_data="vote:yes"),
            InlineKeyboardButton("Website", url="https://oxigram.dev"),
        ]
        await app.send_message(chat_id, "Hi", reply_markup=InlineKeyboardMarkup([buttons]))
        ```
    """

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
        disabled: DisabledButton | None = None,
        pay: bool | None = None,
        style: str | None = None,
        icon_custom_emoji_id: str | None = None,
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
        self.disabled = disabled
        self.pay = pay
        self.style = style
        self.icon_custom_emoji_id = icon_custom_emoji_id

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
            disabled=DisabledButton() if data.get("disabled") else None,
            pay=True if data.get("pay") else None,
            style=data.get("style"),
            icon_custom_emoji_id=data.get("icon_custom_emoji_id"),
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
        elif self.pay:
            button["pay"] = True
        elif self.web_app is not None:
            button["web_app_url"] = self.web_app.url
        elif self.copy_text is not None:
            button["copy_text"] = self.copy_text.text
        elif self.disabled is not None:
            button["disabled"] = True
        else:
            raise ValueError(f"inline button {self.text!r} does nothing: give it an action")
        _add_style(button, self.style, self.icon_custom_emoji_id)
        return button

    def __repr__(self) -> str:
        return f"InlineKeyboardButton(text={self.text!r})"


class InlineKeyboardMarkup(Object):
    """An inline keyboard attached to a message.

    Pass it as ``reply_markup`` when sending or editing a message. Buttons
    are laid out in rows, top to bottom.

    Attributes:
        inline_keyboard (list[list[InlineKeyboardButton]]): The rows of
            buttons. Any sequence of sequences is accepted and stored as
            lists.
        force_reply (bool): Also show the reply interface, as if the user
            tapped "Reply" on the message. It can't be changed by editing the
            keyboard. New past Pyrogram 2.0.106, and keyword-only.

    Example:
        ```python
        from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

        markup = InlineKeyboardMarkup(
            [
                [  # first row
                    InlineKeyboardButton("Like", callback_data="like"),
                    InlineKeyboardButton("Dislike", callback_data="dislike"),
                ],
                [InlineKeyboardButton("Docs", url="https://oxigram.dev/docs/")],
            ]
        )
        await app.send_message(chat_id, "Rate it", reply_markup=markup)
        ```
    """

    def __init__(
        self,
        inline_keyboard: Sequence[Sequence[InlineKeyboardButton]],
        *,
        force_reply: bool | None = None,
    ) -> None:
        self.inline_keyboard = [list(row) for row in inline_keyboard]
        self.force_reply = force_reply

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> InlineKeyboardMarkup:
        return cls(
            [
                [InlineKeyboardButton._from_dict(button) for button in row]
                for row in data.get("inline_keyboard", [])
            ],
            force_reply=data.get("force_reply"),
        )

    def _to_native(self) -> dict[str, Any]:
        markup: dict[str, Any] = {
            "type": "inline",
            "rows": [[button._to_native() for button in row] for row in self.inline_keyboard],
        }
        if self.force_reply:
            markup["force_reply"] = True
        return markup

    def __repr__(self) -> str:
        return f"InlineKeyboardMarkup(rows={len(self.inline_keyboard)})"


def _add_style(button: dict[str, Any], style: str | None, icon_custom_emoji_id: str | None) -> None:
    """Add a button's look to its core JSON, when it has one."""
    if style is not None:
        button["style"] = style
    if icon_custom_emoji_id is not None:
        button["icon_custom_emoji_id"] = str(icon_custom_emoji_id)


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


__all__ = [
    "CallbackGame",
    "CopyTextButton",
    "DisabledButton",
    "InlineKeyboardButton",
    "InlineKeyboardMarkup",
    "LoginUrl",
    "SwitchInlineQueryChosenChat",
    "WebAppInfo",
]
