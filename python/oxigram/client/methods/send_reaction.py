"""`Client.send_reaction` — send (or retract) a reaction on a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def send_reaction(
    self: Client,
    chat_id: int | str,
    message_id: int,
    emoji: str = "",
    big: bool = False,
) -> bool:
    """Send a reaction to a message.

    Returns ``True`` on success, like Pyrogram.

    Pass ``""`` as ``emoji`` (the default) to retract the reaction;
    ``big=True`` shows a bigger and longer animation.
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(
            self._require_client().send_reaction,
            resolved,
            int(message_id),
            emoji,
            bool(big),
        )
    )
