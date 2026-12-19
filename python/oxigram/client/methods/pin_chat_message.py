"""`Client.pin_chat_message` — pin a message in a chat."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def pin_chat_message(
    self: Client,
    chat_id: int | str,
    message_id: int,
    disable_notification: bool = False,
    both_sides: bool = False,
) -> Message | None:
    """Pin a message. In private chats it is pinned for the other side too
    only with ``both_sides``. Returns the service message announcing the
    pin, when Telegram sends one."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().pin_chat_message,
        resolved,
        message_id,
        disable_notification,
        both_sides,
    )
    return await Message._parse(self, json.loads(payload)) if payload else None
