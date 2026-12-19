"""`Client.restrict_chat_member` — restrict what a member can do."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Chat, ChatPermissions
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def restrict_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    permissions: ChatPermissions | None = None,
    until_date: datetime | None = None,
) -> Chat:
    """Restrict what a member of a chat can do (all-False = mute), until
    ``until_date`` if given. Returns the chat."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    if permissions is None:
        permissions = ChatPermissions()
    payload = await self._call(
        self._require_client().restrict_chat_member,
        resolved,
        resolved_user,
        json.dumps(permissions._to_dict()),
        datetime_to_timestamp(until_date),
    )
    return self._chat(payload)
