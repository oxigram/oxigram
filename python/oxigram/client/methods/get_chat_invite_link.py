"""`Client.get_chat_invite_link` — details of one invite link."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def get_chat_invite_link(
    self: Client, chat_id: int | str, invite_link: str
) -> ChatInviteLink:
    """Details of one invite link of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_chat_invite_link, resolved, invite_link)
    return ChatInviteLink(**json.loads(payload))
