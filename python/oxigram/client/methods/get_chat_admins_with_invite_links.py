"""`Client.get_chat_admins_with_invite_links` — the admins who made invite links."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatAdminWithInviteLinks

if TYPE_CHECKING:
    from .. import Client


async def get_chat_admins_with_invite_links(
    self: Client, chat_id: int | str
) -> list[ChatAdminWithInviteLinks]:
    """The administrators of a chat who made invite links, with how many."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_chat_admins_with_invite_links, resolved)
    return [ChatAdminWithInviteLinks(**data) for data in json.loads(payload)]
