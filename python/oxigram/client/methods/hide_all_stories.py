"""`Client.hide_all_stories` — hide the story list."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def hide_all_stories(self: Client) -> bool:
    """Hide the story list from the top of the chat list.

    Undo with :meth:`Client.show_all_stories`.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.hide_all_stories()
        ```
    """
    return bool(await self._call(self._require_client().toggle_all_stories_hidden, True))
