"""`Client.ban_chat_member` — ban (and kick) a member of a chat."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def ban_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    until_date: datetime | None = None,
) -> Message | bool:
    """Ban (and kick) a member of a chat, until ``until_date`` if given
    (otherwise for good). Returns the service message announcing the kick
    when Telegram sends one, else True."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    payload = await self._call(
        self._require_client().ban_chat_member,
        resolved,
        resolved_user,
        datetime_to_timestamp(until_date),
    )
    return await Message._parse(self, json.loads(payload)) if payload else True
