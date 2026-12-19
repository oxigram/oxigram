"""`Client.retract_vote` — take back a vote in a poll."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Poll
    from .. import Client


async def retract_vote(self: Client, chat_id: int | str, message_id: int) -> Poll:
    """Take back the account's vote in a poll. Returns the updated poll."""
    return await self._send_vote(chat_id, message_id, [])
