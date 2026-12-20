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
    """Vote in a poll.

    Pick one option, or several in a poll that allows multiple answers.

    Args:
        chat_id: The chat the poll is in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message that holds the poll.
        options: The index of the option to vote for, counting from ``0``, or an
            iterable of indices.

    Returns:
        The poll, updated with your vote.

    Raises:
        oxigram.errors.OxigramError: When the message holds no poll.

    Example:
        ```python
        # Vote for the first option
        await app.vote_poll(chat_id, message.id, 0)
        ```
    """
    fetched: Any = await self.get_messages(chat_id, message_id)
    poll = fetched.poll if fetched is not None else None
    if poll is None:
        raise errors.OxigramError(f"message {message_id} holds no poll")
    indices = [options] if isinstance(options, int) else list(options)
    data = [poll.options[index].data or b"" for index in indices]
    return await self._send_vote(chat_id, message_id, data)
