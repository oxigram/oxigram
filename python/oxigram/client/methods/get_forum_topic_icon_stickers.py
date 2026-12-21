"""`Client.get_forum_topic_icon_stickers` — the custom emoji for topic icons."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StickerSet

if TYPE_CHECKING:
    from ...types import Sticker
    from .. import Client


async def get_forum_topic_icon_stickers(self: Client) -> list[Sticker]:
    """Get the custom emoji any user may use as the icon of a forum topic.

    New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The custom emoji stickers; pass a sticker's
        :attr:`~oxigram.types.Sticker.custom_emoji_id` as the
        ``icon_custom_emoji_id`` of :meth:`Client.create_forum_topic` or
        :meth:`Client.edit_forum_topic`.

    Example:
        ```python
        icons = await app.get_forum_topic_icon_stickers()
        star = icons[0].custom_emoji_id
        await app.create_forum_topic(chat_id, "Ideas", icon_custom_emoji_id=star)
        ```
    """
    data = await self._call(self._require_client().get_forum_topic_icon_stickers)
    return StickerSet._parse(self, data).stickers
