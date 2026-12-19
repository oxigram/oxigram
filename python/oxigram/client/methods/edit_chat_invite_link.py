"""`Client.edit_chat_invite_link` — edit an invite link."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import ChatInviteLink
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def edit_chat_invite_link(
    self: Client,
    chat_id: int | str,
    invite_link: str,
    name: str | None = None,
    expire_date: datetime | None = None,
    member_limit: int | None = None,
    creates_join_request: bool | None = None,
) -> ChatInviteLink:
    """Change an additional invite link of a chat; arguments left out keep
    their current value."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_chat_invite_link,
        resolved,
        invite_link,
        name,
        datetime_to_timestamp(expire_date),
        member_limit,
        creates_join_request,
    )
    return ChatInviteLink(**json.loads(payload))
