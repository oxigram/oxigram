"""`Client.revoke_chat_invite_link` — revoke an invite link."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def revoke_chat_invite_link(
    self: Client, chat_id: int | str, invite_link: str
) -> ChatInviteLink:
    """Revoke an invite link of a chat. Revoking the primary link creates
    a new one, which is returned; otherwise the revoked link is."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_chat_invite_link, resolved, invite_link, revoked=True
    )
    return ChatInviteLink(**json.loads(payload))
