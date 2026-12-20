"""`Client.send_story_reaction` — react to a story."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stories import native_reaction

if TYPE_CHECKING:
    from .. import Client


async def send_story_reaction(
    self: Client,
    chat_id: int | str,
    story_id: int,
    reaction: str | int | None = None,
    add_to_recent: bool = True,
) -> bool:
    """React to a story, or take your reaction back.

    Args:
        chat_id: The user or channel that posted the story: a numeric chat id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            your own.
        story_id: The id of the story to react to.
        reaction: The reaction: an emoji (``str``) or the id of a custom emoji
            (``int``). ``None`` or an empty string takes your reaction back.
        add_to_recent: Add the reaction to your recently used reactions.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.send_story_reaction("username", story_id, "🔥")

        # Take it back
        await app.send_story_reaction("username", story_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().send_story_reaction,
        resolved,
        story_id,
        native_reaction(reaction),
        add_to_recent,
    )
    return True
