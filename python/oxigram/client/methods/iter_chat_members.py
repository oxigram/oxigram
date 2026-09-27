"""`Client.iter_chat_members` — iterate over the members of a chat."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client


async def iter_chat_members(
    self: Client,
    chat_id: int | str,
    limit: int = 0,
    filter: str | None = None,
) -> AsyncIterator[ChatMember]:
    """Iterate over the members of a chat, paging as needed."""
    offset = 0
    served = 0
    while True:
        members = await self.get_chat_members(chat_id, limit=200, filter=filter, offset=offset)
        if not members:
            return
        for member in members:
            if limit and served >= limit:
                return
            yield member
            served += 1
        offset += len(members)
        if len(members) < 200:
            return
