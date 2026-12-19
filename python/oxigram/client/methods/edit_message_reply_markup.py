"""`Client.edit_message_reply_markup` — swap only the inline keyboard."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def edit_message_reply_markup(
    self: Client,
    chat_id: int | str,
    message_id: int,
    reply_markup: Any | None = None,
) -> Message:
    """Edit only the inline keyboard of a message (the text, caption and
    media stay as they are). Returns the edited Message."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_message_reply_markup,
        resolved,
        int(message_id),
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
