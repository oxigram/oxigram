"""`Client.get_stories_max_ids` — the latest story of each chat."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_stories_max_ids(self: Client, chat_ids: Iterable[int | str]) -> list[int | None]:
    """The id of each chat's latest story (None for none), in the order
    asked; compare with ``ChatStories.max_read_id`` to find unseen ones."""
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    return list(await self._call(self._require_client().get_stories_max_ids, resolved))
