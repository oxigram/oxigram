"""`Client.read_stories` — mark a chat's stories as seen."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def read_stories(self: Client, chat_id: int | str, max_id: int = 0) -> list[int]:
    """Mark a chat's stories as seen.

    Args:
        chat_id: The user or channel whose stories to mark: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for your
            own.
        max_id: Mark the stories up to this id (included). ``0``, the
            default, marks all of them.

    Returns:
        The ids of the stories that were newly marked as seen.

    Example:
        ```python
        await app.read_stories("username")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return list(
        await self._call(self._require_client().read_stories, resolved, max_id or (1 << 31) - 1)
    )
