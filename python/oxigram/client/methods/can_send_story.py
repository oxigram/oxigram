"""`Client.can_send_story` — how many more stories may be posted."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def can_send_story(self: Client, chat_id: int | str = "me") -> int:
    """Check how many more stories you may post in a chat right now.

    When you can't post there at all, Telegram's error says why (for
    example ``STORIES_TOO_MUCH`` when the limit is reached, or a channel that
    needs more boosts) and is raised as the matching
    :class:`~oxigram.errors.RPCError`.

    Args:
        chat_id: Where to post: ``"me"`` / ``"self"`` (the default) for your
            own stories, or a channel, by numeric chat id or username (with or
            without ``@``).

    Returns:
        How many more stories you may post there.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        if await app.can_send_story():
            await app.send_story("me", InputMediaPhoto("photo.jpg"))
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return int(await self._call(self._require_client().can_send_story, resolved))
