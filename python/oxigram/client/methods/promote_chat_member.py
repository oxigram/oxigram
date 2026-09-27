"""`Client.promote_chat_member` — promote (or demote) a member."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatPrivileges

if TYPE_CHECKING:
    from .. import Client


async def promote_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    privileges: ChatPrivileges | None = None,
) -> bool:
    """Promote (or demote, with all-false privileges) a member."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    if privileges is None:
        privileges = ChatPrivileges()
    await self._call(
        self._require_client().promote_chat_member,
        resolved,
        resolved_user,
        json.dumps(privileges._to_dict()),
    )
    return True
