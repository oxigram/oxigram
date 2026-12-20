"""`Client.delete_story` — delete a business account's story."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_story(self: Client, business_connection_id: str, story_id: int) -> bool:
    """Delete a story the bot posted on behalf of a business account it
    manages.

    Needs the connection's ``can_manage_stories`` right. Accounts delete
    their own stories with :meth:`Client.delete_stories`. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        story_id: The story to delete.

    Returns:
        ``True`` on success.

    Example:
        ```python
        story = await app.post_story(connection_id, InputMediaPhoto("photo.jpg"), 86400)
        await app.delete_story(connection_id, story.id)
        ```
    """
    await self._call(self._require_client().delete_stories, 0, [story_id], business_connection_id)
    return True
