"""`Client.pin_chat_message` — pin a message in a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def pin_chat_message(
    self: Client,
    chat_id: int | str,
    message_id: int,
    both_sides: bool = False,
    silent: bool = False,
) -> bool:
    """Pin a message in a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().pin_chat_message, resolved, int(message_id), both_sides, silent
    )
    return True
