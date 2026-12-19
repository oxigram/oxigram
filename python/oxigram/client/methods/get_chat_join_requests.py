"""`Client.get_chat_join_requests` — the pending requests to join a chat."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ChatJoiner
from .get_chat_invite_link_joiners import _joiners

if TYPE_CHECKING:
    from .. import Client


async def get_chat_join_requests(
    self: Client, chat_id: int | str, limit: int = 0, query: str = ""
) -> AsyncIterator[ChatJoiner]:
    """Iterate over the pending requests to join a chat, optionally only
    those whose user matches ``query``. ``limit`` 0 means all of them."""
    async for joiner in _joiners(self, chat_id, limit, requested=True, query=query or None):
        yield joiner
