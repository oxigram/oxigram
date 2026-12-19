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
    """React to a story with an emoji (``str``) or a custom emoji id
    (``int``); None takes the reaction back. ``add_to_recent`` puts the
    reaction among the account's recently used ones."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().send_story_reaction,
        resolved,
        story_id,
        native_reaction(reaction),
        add_to_recent,
    )
    return True
