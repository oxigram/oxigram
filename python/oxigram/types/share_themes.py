"""Share themes, past Pyrogram 2.0.106: the theme of the screen for sharing
a link to a user or chat (`ChatShareTheme` and its kinds), the backdrops it
may use (`ChatShareThemeBackdrop`), and the `EmojiType` kinds it shows."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .gifts import UniqueGift, UniqueGiftBackdropColors
from .object import Object

if TYPE_CHECKING:
    from ..client import Client


class EmojiType(Object):
    """An emoji: :class:`EmojiTypeEmoji` or :class:`EmojiTypeCustomEmoji`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"emoji"`` or ``"custom_emoji"``.
    """

    type: str

    @staticmethod
    def _from_dict(data: dict[str, Any] | None) -> EmojiType | None:
        kind = (data or {}).get("type")
        if data is None or kind is None:
            return None
        if kind == "emoji":
            return EmojiTypeEmoji(emoji=data.get("emoji") or "")
        if kind == "custom_emoji":
            return EmojiTypeCustomEmoji(custom_emoji_id=data.get("custom_emoji_id") or "")
        return None


class EmojiTypeEmoji(EmojiType):
    """A regular emoji.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"emoji"``.
        emoji (str): The emoji.
    """

    def __init__(self, *, emoji: str) -> None:
        self.type = "emoji"
        self.emoji = emoji


class EmojiTypeCustomEmoji(EmojiType):
    """A custom emoji.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"custom_emoji"``.
        custom_emoji_id (str): The custom emoji's identifier; pass it to
            :meth:`Client.get_custom_emoji_stickers` for its sticker.
    """

    def __init__(self, *, custom_emoji_id: str) -> None:
        self.type = "custom_emoji"
        self.custom_emoji_id = custom_emoji_id


class ChatShareTheme(Object):
    """The theme of the screen for sharing a link to a user or chat
    (``Chat.share_theme``): :class:`ChatShareThemeEmoji` or
    :class:`ChatShareThemeUniqueGift`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"emoji"`` or ``"unique_gift"``.
    """

    type: str

    @staticmethod
    def _from_dict(client: Client | None, data: dict[str, Any] | None) -> ChatShareTheme | None:
        kind = (data or {}).get("type")
        if data is None or kind is None:
            return None
        if kind == "emoji":
            emojis = [EmojiType._from_dict(emoji) for emoji in data.get("emojis") or []]
            return ChatShareThemeEmoji(
                emojis=[emoji for emoji in emojis if emoji is not None],
                background_backdrop_id=data.get("background_backdrop_id"),
            )
        if kind == "unique_gift":
            gift = UniqueGift._from_dict(client, data.get("gift"))
            return ChatShareThemeUniqueGift(gift=gift) if gift is not None else None
        return None


class ChatShareThemeEmoji(ChatShareTheme):
    """A share theme of emoji placed on a background.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"emoji"``.
        emojis (list[EmojiType]): The emoji, 0-6 regular or custom ones.
        background_backdrop_id (int): The backdrop used as the background
            (see :meth:`Client.get_chat_share_theme_backdrops`). ``None`` for
            the default background.
    """

    def __init__(
        self, *, emojis: list[EmojiType], background_backdrop_id: int | None = None
    ) -> None:
        self.type = "emoji"
        self.emojis = emojis
        self.background_backdrop_id = background_backdrop_id


class ChatShareThemeUniqueGift(ChatShareTheme):
    """A share theme based on a unique gift the user or chat owns.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"unique_gift"``.
        gift (UniqueGift): The gift.
    """

    def __init__(self, *, gift: UniqueGift) -> None:
        self.type = "unique_gift"
        self.gift = gift


class ChatShareThemeBackdrop(Object):
    """A backdrop a share theme may use as its background.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The backdrop's identifier, as
            ``ChatShareThemeEmoji.background_backdrop_id`` names it.
        name (str): The backdrop's name.
        colors (UniqueGiftBackdropColors): The backdrop's colors.
    """

    def __init__(self, *, id: int, name: str, colors: UniqueGiftBackdropColors | None) -> None:
        self.id = id
        self.name = name
        self.colors = colors

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ChatShareThemeBackdrop:
        return cls(
            id=data.get("id") or 0,
            name=data.get("name") or "",
            colors=UniqueGiftBackdropColors._from_dict(data.get("colors")),
        )


class ChatShareThemeBackdrops(Object):
    """The backdrops share themes may use, as
    :meth:`Client.get_chat_share_theme_backdrops` returns them.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        backdrops (list[ChatShareThemeBackdrop]): The backdrops.
    """

    def __init__(self, *, backdrops: list[ChatShareThemeBackdrop]) -> None:
        self.backdrops = backdrops

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ChatShareThemeBackdrops:
        return cls(
            backdrops=[ChatShareThemeBackdrop._from_dict(b) for b in data.get("backdrops") or []]
        )
