"""`Client.forward_messages` — forward messages to another chat."""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING, overload

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


@overload
async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int,
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
) -> Message: ...


@overload
async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
) -> list[Message]: ...


async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int | Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
) -> Message | list[Message]:
    """Forward messages of ``from_chat_id`` to ``chat_id``. One id returns
    the forwarded Message, an iterable a list of them; ``message_thread_id``
    posts them in a forum topic."""
    single = isinstance(message_ids, int)
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    to_chat = await self._resolve_chat_id(chat_id)
    from_chat = await self._resolve_chat_id(from_chat_id)
    payload = await self._call(
        self._require_client().forward_messages,
        to_chat,
        from_chat,
        ids,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        message_thread_id,
    )
    messages = [await Message._parse(self, data) for data in json.loads(payload)]
    return messages[0] if single else messages
