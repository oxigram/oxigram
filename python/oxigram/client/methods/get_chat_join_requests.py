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
    """Iterate over the pending requests to join a chat.

    Requests come from users who opened a link made with
    ``creates_join_request``. They are fetched 100 at a time as you iterate.
    Answer them with :meth:`Client.approve_chat_join_request` and
    :meth:`Client.decline_chat_join_request`.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        limit: How many requests to yield at most. ``0``, the default, yields
            all of them.
        query: Only yield the requests whose user matches this text. Empty,
            the default, yields every request.

    Yields:
        The pending requests, each with the user who made it (``pending`` is
        set).

    Example:
        ```python
        async for request in app.get_chat_join_requests(chat_id):
            print(request.user.id, request.bio)
        ```
    """
    async for joiner in _joiners(self, chat_id, limit, requested=True, query=query or None):
        yield joiner
