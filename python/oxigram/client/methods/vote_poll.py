"""`Client.vote_poll` — vote in a poll."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:
    from ...types import Poll
    from .. import Client


async def vote_poll(
    self: Client, chat_id: int | str, message_id: int, options: int | Iterable[int]
) -> Poll:
    """Vote for one option of a poll, or several of a multiple-answer poll
    (0-based indices). Returns the updated poll."""
    fetched: Any = await self.get_messages(chat_id, message_id)
    poll = fetched.poll if fetched is not None else None
    if poll is None:
        raise errors.OxigramError(f"message {message_id} holds no poll")
    indices = [options] if isinstance(options, int) else list(options)
    data = [poll.options[index].data or b"" for index in indices]
    return await self._send_vote(chat_id, message_id, data)
