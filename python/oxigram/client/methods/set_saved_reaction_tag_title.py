"""`Client.set_saved_reaction_tag_title` — name a Saved Messages tag."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stories import native_reaction

if TYPE_CHECKING:
    from .. import Client


async def set_saved_reaction_tag_title(
    self: Client, reaction: str | int, title: str | None = None
) -> bool:
    """Name the tag a reaction puts on messages in your Saved Messages.

    Telegram Premium only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        reaction: The tag's reaction: an emoji (``str``) or the id of a custom
            emoji (``int``).
        title: The tag's name, up to 12 characters. Left out or empty, it
            removes the name.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``reaction`` is empty.

    Example:
        ```python
        await app.set_saved_reaction_tag_title("👍", "To read")
        ```
    """
    native = native_reaction(reaction)
    if native is None:
        raise ValueError("a tag needs a reaction")
    return bool(
        await self._call(self._require_client().set_saved_reaction_tag_title, native, title or None)
    )
