"""`Client.create_chat_invite_link` — create an additional invite link."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import ChatInviteLink
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def create_chat_invite_link(
    self: Client,
    chat_id: int | str,
    name: str | None = None,
    expire_date: datetime | None = None,
    member_limit: int | None = None,
    creates_join_request: bool | None = None,
) -> ChatInviteLink:
    """Create an additional invite link for a chat: optionally named,
    expiring, limited to ``member_limit`` joins, or turning joins into
    requests the admins approve."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_chat_invite_link,
        resolved,
        name,
        datetime_to_timestamp(expire_date),
        member_limit,
        bool(creates_join_request),
    )
    return ChatInviteLink(**json.loads(payload))
