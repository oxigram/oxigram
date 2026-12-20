"""`Client.get_chat_share_theme_backdrops` — the backdrops share themes may use."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatShareThemeBackdrops

if TYPE_CHECKING:
    from .. import Client


async def get_chat_share_theme_backdrops(self: Client) -> ChatShareThemeBackdrops:
    """Get the backdrops the theme of the screen for sharing a link to a
    user or chat may use as its background.

    ``ChatShareThemeEmoji.background_backdrop_id`` (in ``Chat.share_theme``)
    names one of them. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The backdrops.

    Example:
        ```python
        for backdrop in (await app.get_chat_share_theme_backdrops()).backdrops:
            print(backdrop.id, backdrop.name)
        ```
    """
    return ChatShareThemeBackdrops._from_dict(
        await self._call(self._require_client().get_share_theme_backdrops)
    )
