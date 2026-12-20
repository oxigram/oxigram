"""`Client.get_boosts` — iterate over a chat's boosts."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ChatBoost

if TYPE_CHECKING:
    from .. import Client


async def get_boosts(
    self: Client, chat_id: int | str, limit: int = 0, *, only_gift_codes: bool = False
) -> AsyncIterator[ChatBoost]:
    """Iterate over the boosts a chat received.

    User accounts only, for chats they administer. Boosts are fetched 100 at
    a time as you iterate. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).
        limit: How many boosts to yield at most. ``0``, the default, yields
            all of them.
        only_gift_codes: Only yield the boosts from Telegram Premium gift
            codes and giveaways.

    Yields:
        The chat's boosts, with who boosted it and until when.

    Example:
        ```python
        async for boost in app.get_boosts("channel"):
            print(boost.boost_id, boost.expiration_date)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset = ""
    while True:
        page = await self._call(
            self._require_client().get_boosts,
            resolved,
            offset,
            min(100, total - current),
            only_gift_codes,
        )
        boosts = page.get("boosts") or []
        for data in boosts:
            yield ChatBoost._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not boosts or not offset:
            return
