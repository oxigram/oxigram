"""`Client.get_message_reactors` — who reacted to a message."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import MessageReactor
from ._stories import native_reaction

if TYPE_CHECKING:
    from .. import Client


async def get_message_reactors(
    self: Client,
    chat_id: int | str,
    message_id: int,
    reaction: str | int | None = None,
    limit: int = 0,
) -> AsyncIterator[MessageReactor]:
    """Iterate over who reacted to a message, and with which reaction.

    Works in groups and private chats where the reactions are visible, not
    in channels. User accounts only. Reactions are fetched 100 at a time as
    you iterate. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).
        message_id: The message's id.
        reaction: Only yield this reaction: an emoji (``str``) or the id of a
            custom emoji (``int``). Left out, every reaction.
        limit: How many reactions to yield at most. ``0``, the default,
            yields all of them.

    Yields:
        Who reacted, newest first.

    Example:
        ```python
        async for reactor in app.get_message_reactors(chat_id, message.id):
            print(reactor.user.first_name, reactor.reaction.emoji)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset: str | None = None
    while True:
        page = await self._call(
            self._require_client().get_message_reactors,
            resolved,
            message_id,
            native_reaction(reaction),
            offset,
            min(100, total - current),
        )
        reactors = page.get("reactors") or []
        for data in reactors:
            yield MessageReactor._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset")
        if not reactors or not offset:
            return
