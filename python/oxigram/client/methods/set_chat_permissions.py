"""`Client.set_chat_permissions` — set the default member permissions of a group."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Chat, ChatPermissions

if TYPE_CHECKING:
    from .. import Client


async def set_chat_permissions(
    self: Client, chat_id: int | str, permissions: ChatPermissions
) -> Chat:
    """Set what members of a group may do by default. Returns the chat."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().set_chat_permissions,
        resolved,
        json.dumps(permissions._to_dict()),
    )
    return self._chat(payload)
