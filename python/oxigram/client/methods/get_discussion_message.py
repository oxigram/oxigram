"""`Client.get_discussion_message` — where a channel post's comments live."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def get_discussion_message(self: Client, chat_id: int | str, message_id: int) -> Message:
    """The copy of a channel post in the linked discussion group; reply to
    it to comment on the post."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_discussion_message, resolved, message_id)
    return await Message._parse(self, json.loads(payload))
