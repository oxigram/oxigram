"""`Client.get_chat_event_log` — a supergroup's or channel's admin log."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterable
from typing import TYPE_CHECKING

from ...types import ChatEvent

if TYPE_CHECKING:
    from ...types import ChatEventFilter
    from .. import Client


async def get_chat_event_log(
    self: Client,
    chat_id: int | str,
    query: str = "",
    offset_id: int = 0,
    limit: int = 0,
    filters: ChatEventFilter | None = None,
    user_ids: Iterable[int | str] | None = None,
) -> AsyncIterator[ChatEvent]:
    """Iterate over the admin log of a supergroup or channel, newest first.

    The admin log records what administrators and members did in the chat
    during the last 48 hours. Events are fetched 100 at a time as you iterate.
    You need to be an administrator.

    Args:
        chat_id: The supergroup or channel: a numeric chat id or a username
            (with or without ``@``).
        query: Only list events that match this text.
        offset_id: Start below the event with this id (it is not included).
            ``0``, the default, starts from the newest event.
        limit: How many events to yield at most. ``0``, the default, yields all
            of them.
        filters: Which kinds of events to list, as a
            :class:`~oxigram.types.ChatEventFilter`. Omitted, every kind is
            listed.
        user_ids: Only list events by these users: an iterable of numeric user
            ids or usernames (with or without ``@``).

    Yields:
        The chat's admin log events, newest first.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        from oxigram.types import ChatEventFilter

        async for event in app.get_chat_event_log(chat_id, limit=50):
            print(event.date, event.user.id, event.action)

        # Only bans, restrictions and promotions
        async for event in app.get_chat_event_log(
            chat_id, filters=ChatEventFilter(new_restrictions=True, new_privileges=True)
        ):
            print(event.action)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    admins = [await self._resolve_chat_id(user) for user in user_ids] if user_ids else None
    event_filter = filters._to_dict() if filters else None
    current = 0
    total = abs(limit) or 1 << 31
    page_size = min(100, total)
    while True:
        events = await self._call(
            self._require_client().get_chat_event_log,
            resolved,
            query,
            offset_id,
            page_size,
            event_filter,
            admins,
        )
        if not events:
            return
        offset_id = events[-1]["id"]
        for data in events:
            yield await ChatEvent._parse(self, data)
            current += 1
            if current >= total:
                return
