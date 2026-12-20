"""`Client.get_saved_reaction_tags` — the tags of Saved Messages."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import SavedReactionTag

if TYPE_CHECKING:
    from .. import Client


async def get_saved_reaction_tags(
    self: Client, chat_id: int | str | None = None
) -> list[SavedReactionTag]:
    """Get the reactions that tag messages in your Saved Messages.

    Telegram Premium accounts tag saved messages by reacting to them. User
    accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: Only count the messages that came from this chat: a numeric
            chat id or a username (with or without ``@``). Left out, every
            saved message counts.

    Returns:
        The tags, with their names and how many messages carry each.

    Example:
        ```python
        for tag in await app.get_saved_reaction_tags():
            print(tag.reaction.emoji, tag.title, tag.count)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    payload = await self._call(self._require_client().get_saved_reaction_tags, resolved)
    return [SavedReactionTag._parse(data) for data in payload]
