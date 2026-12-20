"""`Client.retract_vote` — take back a vote in a poll."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Poll
    from .. import Client


async def retract_vote(self: Client, chat_id: int | str, message_id: int) -> Poll:
    """Take back your vote in a poll.

    Args:
        chat_id: The chat the poll is in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message that holds the poll.

    Returns:
        The poll, updated without your vote.

    Raises:
        oxigram.errors.OxigramError: When the message holds no poll.

    Example:
        ```python
        await app.retract_vote(chat_id, message.id)
        ```
    """
    return await self._send_vote(chat_id, message_id, [])
