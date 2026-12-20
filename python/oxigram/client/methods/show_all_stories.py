"""`Client.show_all_stories` — show the story list again."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def show_all_stories(self: Client) -> bool:
    """Show the story list at the top of the chat list again.

    Undoes :meth:`Client.hide_all_stories`.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.show_all_stories()
        ```
    """
    return bool(await self._call(self._require_client().toggle_all_stories_hidden, False))
