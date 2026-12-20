"""Rich text, past Pyrogram 2.0.106: the formatted text of rich messages
(:class:`RichText` and its kinds), and the buttons in them
(:class:`RichMessageButton`).

Rich text takes three forms, as in the Bot API: a plain ``str``, a list of
rich texts shown one after another, or one of the ``RichText*`` kinds, which
wrap a rich text in a style (bold, a link, ...) or stand alone (a custom
emoji, a formula, ...).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, ClassVar

from .inline_keyboard import (
    CopyTextButton,
    DisabledButton,
    LoginUrl,
    SwitchInlineQueryChosenChat,
    WebAppInfo,
    _b64decode,
    _b64encode,
)
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client

# `kind` -> how a schema value of that kind becomes its Python value; the
# block kinds are added by `rich_message`.
_PARSERS: dict[str, Callable[[Client | None, Any], Any]] = {}
# `kind` -> how a Python value of that kind becomes the core's JSON; media
# collects the files a rich message to send names, which go beside it
_NATIVE: dict[str, Callable[[Any, list[Any] | None], Any]] = {}


class _RichObject(Object):
    """A rich message object whose attributes are listed in ``_fields``
    (name, kind): parsed from schema JSON, and sent back, by kind."""

    _fields: ClassVar[tuple[tuple[str, str], ...]] = ()

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> Any:
        values = {}
        for name, kind in cls._fields:
            value = data.get(name)
            values[name] = None if value is None else _PARSERS.get(kind, _same)(client, value)
        return cls(**values)

    def _to_native(self, media: list[Any] | None = None) -> dict[str, Any]:
        out: dict[str, Any] = {}
        kind_name = getattr(type(self), "type", None)
        if kind_name:
            out["type"] = kind_name
        for name, kind in self._fields:
            value = getattr(self, name)
            if value is not None:
                out[name] = _NATIVE.get(kind, _plain)(value, media)
        return out

    def __repr__(self) -> str:
        values = ", ".join(
            f"{name}={getattr(self, name)!r}"
            for name, _ in self._fields
            if getattr(self, name) is not None
        )
        return f"{type(self).__name__}({values})"


def _same(_client: Client | None, value: Any) -> Any:
    return value


def _plain(value: Any, _media: list[Any] | None) -> Any:
    return value


class RichText(_RichObject):
    """Rich formatted text: the base of the ``RichText*`` kinds.

    Wherever rich text goes (``text`` attributes of rich blocks, captions,
    ...), a plain ``str``, or a list of rich texts shown one after another,
    may stand in for it. Received rich text holds the same three forms.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): The kind of rich text, such as ``"bold"`` or ``"url"``.
    """

    type: ClassVar[str] = ""


def _parse_rich_text(client: Client | None, data: Any) -> str | list[Any] | RichText:
    """A schema rich text: a string, a list, or an object tagged by
    ``type`` (an unknown kind shows as nothing)."""
    if data is None:
        return ""
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        return [_parse_rich_text(client, item) for item in data]
    kind = _RICH_TEXT_TYPES.get(data.get("type", ""))
    if kind is None:
        return ""
    return kind._from_dict(client, data)


def _rich_text_native(value: Any, media: list[Any] | None = None) -> Any:
    """A rich text as the core takes it: strings and lists as they are,
    the kinds as tagged objects."""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return [_rich_text_native(item, media) for item in value]
    if isinstance(value, RichText):
        return value._to_native(media)
    raise TypeError(f"unsupported rich text {value!r}: use a str, a list or a RichText")


def _user_native(value: Any, _media: list[Any] | None) -> int:
    if isinstance(value, User):
        if value.id is None:
            raise ValueError("a mentioned user needs an id")
        return value.id
    return int(value)


_USER_LINK = re.compile(r"tg://user\?id=(\d+)$")


class RichMessageButton(Object):
    """A button in a rich message (:class:`RichBlockButtons`, :class:`RichTextButton`).

    Besides ``text`` and ``style``, give exactly one of the other arguments:
    it says what pressing the button does. If several are given, only the
    first in this order is sent: ``callback_data``, ``url``, ``login_url``,
    ``switch_inline_query_chosen_chat``, ``switch_inline_query``,
    ``switch_inline_query_current_chat``, ``web_app``, ``copy_text``,
    ``disabled``.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str | list | RichText): The button's text: plain text, custom
            emoji (:class:`RichTextCustomEmoji`) and dates
            (:class:`RichTextDateTime`) only.
        style (str): The button's look: ``"primary"``, ``"danger"``,
            ``"success"``, or ``"link"`` (a link without borders; callback
            buttons only). ``None`` for the app's own style.
        url (str): A link to open. ``tg://user?id=<user_id>`` opens a user's
            profile.
        callback_data (str | bytes): Data sent back to the bot in a
            :class:`~oxigram.types.CallbackQuery`, 1 to 64 bytes.
        web_app (WebAppInfo): A Web App to open; in private chats only.
        login_url (LoginUrl): A site to open with the user logged in to it
            through Telegram.
        switch_inline_query (str): Let the user pick a chat and start the
            bot's inline mode there with this query typed in (may be empty).
        switch_inline_query_current_chat (str): Start the bot's inline mode
            in the current chat with this query typed in (may be empty).
        switch_inline_query_chosen_chat (SwitchInlineQueryChosenChat): Let
            the user pick a chat, of the kinds it allows, and start the bot's
            inline mode there.
        copy_text (CopyTextButton): Copy a text to the user's clipboard.
        disabled (DisabledButton): Show the button disabled: pressing it does
            nothing.
    """

    def __init__(
        self,
        text: str | list[Any] | RichText,
        *,
        style: str | None = None,
        url: str | None = None,
        callback_data: str | bytes | None = None,
        web_app: WebAppInfo | None = None,
        login_url: LoginUrl | None = None,
        switch_inline_query: str | None = None,
        switch_inline_query_current_chat: str | None = None,
        switch_inline_query_chosen_chat: SwitchInlineQueryChosenChat | None = None,
        copy_text: CopyTextButton | None = None,
        disabled: DisabledButton | None = None,
    ) -> None:
        self.text = text
        self.style = style
        self.url = url
        self.callback_data = callback_data
        self.web_app = web_app
        self.login_url = login_url
        self.switch_inline_query = switch_inline_query
        self.switch_inline_query_current_chat = switch_inline_query_current_chat
        self.switch_inline_query_chosen_chat = switch_inline_query_chosen_chat
        self.copy_text = copy_text
        self.disabled = disabled

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> RichMessageButton:
        callback_data: str | bytes | None = data.get("callback_data")
        if "callback_data_b64" in data:
            callback_data = _b64decode(data["callback_data_b64"])
        url = data.get("url")
        if url is None and data.get("user_id") is not None:
            url = f"tg://user?id={data['user_id']}"
        chosen = data.get("switch_inline_query_chosen_chat")
        return cls(
            _parse_rich_text(client, data.get("text")),
            style=data.get("style"),
            url=url,
            callback_data=callback_data,
            web_app=WebAppInfo(data["web_app_url"]) if "web_app_url" in data else None,
            login_url=LoginUrl._from_dict(data["login_url"]) if "login_url" in data else None,
            # a chosen-chat button also carries its query as a plain one
            switch_inline_query=None if chosen else data.get("switch_inline_query"),
            switch_inline_query_current_chat=data.get("switch_inline_query_current_chat"),
            switch_inline_query_chosen_chat=(
                SwitchInlineQueryChosenChat._from_dict(chosen) if chosen else None
            ),
            copy_text=CopyTextButton(data["copy_text"]) if "copy_text" in data else None,
            disabled=DisabledButton() if data.get("disabled") else None,
        )

    def _to_native(self) -> dict[str, Any]:
        """The button as the core takes it: its rich ``text``, its ``style``,
        and what it does as an inline keyboard button's JSON (``button``).
        A ``tg://user?id=`` link becomes a ``user_id`` button, which the
        client gives its access hash."""
        button: dict[str, Any] = {"text": ""}
        user = _USER_LINK.match(self.url or "")
        if isinstance(self.callback_data, bytes):
            button["callback_data_b64"] = _b64encode(self.callback_data)
        elif self.callback_data is not None:
            button["callback_data"] = self.callback_data
        elif user is not None:
            button["user_id"] = int(user.group(1))
        elif self.url is not None:
            button["url"] = self.url
        elif self.login_url is not None:
            button["login_url"] = self.login_url._to_native()
        elif self.switch_inline_query_chosen_chat is not None:
            chosen = self.switch_inline_query_chosen_chat._to_native()
            button["switch_inline_query_chosen_chat"] = chosen
        elif self.switch_inline_query is not None:
            button["switch_inline_query"] = self.switch_inline_query
        elif self.switch_inline_query_current_chat is not None:
            button["switch_inline_query_current_chat"] = self.switch_inline_query_current_chat
        elif self.web_app is not None:
            button["web_app_url"] = self.web_app.url
        elif self.copy_text is not None:
            button["copy_text"] = self.copy_text.text
        elif self.disabled is not None:
            button["disabled"] = True
        else:
            raise ValueError(f"rich message button {self.text!r} does nothing: give it an action")
        return {"text": _rich_text_native(self.text), "style": self.style, "button": button}

    def __repr__(self) -> str:
        return f"RichMessageButton(text={self.text!r})"


class RichTextBold(RichText):
    """A bold text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"bold"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "bold"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextItalic(RichText):
    """An italic text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"italic"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "italic"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextUnderline(RichText):
    """An underlined text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"underline"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "underline"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextStrikethrough(RichText):
    """A strikethrough text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"strikethrough"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "strikethrough"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextSpoiler(RichText):
    """A text covered by a spoiler.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"spoiler"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "spoiler"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextDateTime(RichText):
    """A date and time, shown formatted for the user.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"date_time"``.
        text (str | list | RichText): The text shown where the date can't be formatted.
        unix_time (int): The date and time, as a Unix timestamp.
        date_time_format (str): How to show it: ``"r"`` for a relative time, or an
            optional ``"w"`` (day of the week), then ``"d"`` or ``"D"`` (short or long
            date), then ``"t"`` or ``"T"`` (short or long time). Empty to show the text
            as it is.
    """

    type: ClassVar[str] = "date_time"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("unix_time", "int"),
        ("date_time_format", "str"),
    )

    def __init__(
        self,
        text: str | list[Any] | RichText,
        unix_time: int,
        date_time_format: str,
    ) -> None:
        self.text = text
        self.unix_time = unix_time
        self.date_time_format = date_time_format


class RichTextTextMention(RichText):
    """A mention of a user by their id, for users without a username.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"text_mention"``.
        text (str | list | RichText): The text.
        user (User): The mentioned user. When sending, their numeric id may stand in for
            the :class:`~oxigram.types.User`.
    """

    type: ClassVar[str] = "text_mention"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("user", "user"),
    )

    def __init__(self, text: str | list[Any] | RichText, user: User | int) -> None:
        self.text = text
        self.user = user


class RichTextSubscript(RichText):
    """A subscript text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"subscript"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "subscript"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextSuperscript(RichText):
    """A superscript text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"superscript"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "superscript"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextMarked(RichText):
    """A marked (highlighted) text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"marked"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "marked"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextCode(RichText):
    """A monospaced text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"code"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "code"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class RichTextCustomEmoji(RichText):
    """A custom emoji.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"custom_emoji"``.
        custom_emoji_id (str): The custom emoji's id;
            :meth:`Client.get_custom_emoji_stickers` gives its sticker.
        alternative_text (str): The emoji shown where the custom emoji can't be.
    """

    type: ClassVar[str] = "custom_emoji"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("custom_emoji_id", "str"),
        ("alternative_text", "str"),
    )

    def __init__(self, custom_emoji_id: str, alternative_text: str) -> None:
        self.custom_emoji_id = custom_emoji_id
        self.alternative_text = alternative_text


class RichTextMathematicalExpression(RichText):
    """A mathematical expression, inline.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"mathematical_expression"``.
        expression (str): The expression, in LaTeX.
    """

    type: ClassVar[str] = "mathematical_expression"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("expression", "str"),)

    def __init__(self, expression: str) -> None:
        self.expression = expression


class RichTextUrl(RichText):
    """A text that links to a URL.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"url"``.
        text (str | list | RichText): The text.
        url (str): The URL it links to.
    """

    type: ClassVar[str] = "url"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("url", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, url: str) -> None:
        self.text = text
        self.url = url


class RichTextEmailAddress(RichText):
    """A text that links to an email address.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"email_address"``.
        text (str | list | RichText): The text.
        email_address (str): The email address.
    """

    type: ClassVar[str] = "email_address"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("email_address", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, email_address: str) -> None:
        self.text = text
        self.email_address = email_address


class RichTextPhoneNumber(RichText):
    """A text that links to a phone number.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"phone_number"``.
        text (str | list | RichText): The text.
        phone_number (str): The phone number.
    """

    type: ClassVar[str] = "phone_number"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("phone_number", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, phone_number: str) -> None:
        self.text = text
        self.phone_number = phone_number


class RichTextBankCardNumber(RichText):
    """A bank card number.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"bank_card_number"``.
        text (str | list | RichText): The text.
        bank_card_number (str): The card number.
    """

    type: ClassVar[str] = "bank_card_number"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("bank_card_number", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, bank_card_number: str) -> None:
        self.text = text
        self.bank_card_number = bank_card_number


class RichTextTonAddress(RichText):
    """An address in the TON blockchain.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"ton_address"``.
        text (str | list | RichText): The address as shown.
        address (str): The address.
    """

    type: ClassVar[str] = "ton_address"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("address", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, address: str) -> None:
        self.text = text
        self.address = address


class RichTextMention(RichText):
    """A mention of a user or chat by its username.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"mention"``.
        text (str | list | RichText): The text.
        username (str): The username, without ``@``.
    """

    type: ClassVar[str] = "mention"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("username", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, username: str) -> None:
        self.text = text
        self.username = username


class RichTextHashtag(RichText):
    """A hashtag.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"hashtag"``.
        text (str | list | RichText): The text.
        hashtag (str): The hashtag, without ``#``.
    """

    type: ClassVar[str] = "hashtag"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("hashtag", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, hashtag: str) -> None:
        self.text = text
        self.hashtag = hashtag


class RichTextCashtag(RichText):
    """A cashtag.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"cashtag"``.
        text (str | list | RichText): The text.
        cashtag (str): The cashtag, without ``$``.
    """

    type: ClassVar[str] = "cashtag"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("cashtag", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, cashtag: str) -> None:
        self.text = text
        self.cashtag = cashtag


class RichTextBotCommand(RichText):
    """A bot command.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"bot_command"``.
        text (str | list | RichText): The text.
        bot_command (str): The command, without ``/``.
    """

    type: ClassVar[str] = "bot_command"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("bot_command", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, bot_command: str) -> None:
        self.text = text
        self.bot_command = bot_command


class RichTextButton(RichText):
    """A button inside the text.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"button"``.
        button (RichMessageButton): The button.
    """

    type: ClassVar[str] = "button"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("button", "button"),)

    def __init__(self, button: RichMessageButton) -> None:
        self.button = button


class RichTextAnchor(RichText):
    """An anchor that links in the same message can point at.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"anchor"``.
        name (str): The anchor's name.
    """

    type: ClassVar[str] = "anchor"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("name", "str"),)

    def __init__(self, name: str) -> None:
        self.name = name


class RichTextAnchorLink(RichText):
    """A link to an anchor in the same message.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"anchor_link"``.
        text (str | list | RichText): The link's text.
        anchor_name (str): The name of the anchor it links to. Empty links back to the
            top of the message.
    """

    type: ClassVar[str] = "anchor_link"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("anchor_name", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, anchor_name: str) -> None:
        self.text = text
        self.anchor_name = anchor_name


class RichTextReference(RichText):
    """A referenced text, such as a footnote, that links can point at.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"reference"``.
        text (str | list | RichText): The referenced text.
        name (str): The reference's name.
    """

    type: ClassVar[str] = "reference"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("name", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, name: str) -> None:
        self.text = text
        self.name = name


class RichTextReferenceLink(RichText):
    """A link to a reference in the same message.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"reference_link"``.
        text (str | list | RichText): The link's text.
        reference_name (str): The name of the reference it links to.
    """

    type: ClassVar[str] = "reference_link"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("reference_name", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, reference_name: str) -> None:
        self.text = text
        self.reference_name = reference_name


_RICH_TEXT_TYPES: dict[str, type[RichText]] = {
    kind.type: kind
    for kind in (
        RichTextBold,
        RichTextItalic,
        RichTextUnderline,
        RichTextStrikethrough,
        RichTextSpoiler,
        RichTextDateTime,
        RichTextTextMention,
        RichTextSubscript,
        RichTextSuperscript,
        RichTextMarked,
        RichTextCode,
        RichTextCustomEmoji,
        RichTextMathematicalExpression,
        RichTextUrl,
        RichTextEmailAddress,
        RichTextPhoneNumber,
        RichTextBankCardNumber,
        RichTextTonAddress,
        RichTextMention,
        RichTextHashtag,
        RichTextCashtag,
        RichTextBotCommand,
        RichTextButton,
        RichTextAnchor,
        RichTextAnchorLink,
        RichTextReference,
        RichTextReferenceLink,
    )
}

_PARSERS.update(
    rt=_parse_rich_text,
    user=User._parse,
    button=RichMessageButton._from_dict,
    buttons=lambda client, data: [RichMessageButton._from_dict(client, b) for b in data],
)
_NATIVE.update(
    rt=_rich_text_native,
    user=_user_native,
    button=lambda button, _media: button._to_native(),
    buttons=lambda buttons, _media: [button._to_native() for button in buttons],
)

__all__ = [
    "RichMessageButton",
    "RichText",
    "RichTextAnchor",
    "RichTextAnchorLink",
    "RichTextBankCardNumber",
    "RichTextBold",
    "RichTextBotCommand",
    "RichTextButton",
    "RichTextCashtag",
    "RichTextCode",
    "RichTextCustomEmoji",
    "RichTextDateTime",
    "RichTextEmailAddress",
    "RichTextHashtag",
    "RichTextItalic",
    "RichTextMarked",
    "RichTextMathematicalExpression",
    "RichTextMention",
    "RichTextPhoneNumber",
    "RichTextReference",
    "RichTextReferenceLink",
    "RichTextSpoiler",
    "RichTextStrikethrough",
    "RichTextSubscript",
    "RichTextSuperscript",
    "RichTextTextMention",
    "RichTextTonAddress",
    "RichTextUnderline",
    "RichTextUrl",
]
