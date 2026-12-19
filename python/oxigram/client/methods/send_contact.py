"""`Client.send_contact` — send a phone contact."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_contact(
    self: Client,
    chat_id: int | str,
    phone_number: str,
    first_name: str,
    last_name: str | None = None,
    vcard: str | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a phone contact. Returns the sent Message."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_contact,
        resolved,
        str(phone_number),
        str(first_name),
        last_name,
        vcard,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
