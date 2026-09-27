"""`Client.get_chat_members` — one page of chat members."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client


async def get_chat_members(
    self: Client,
    chat_id: int | str,
    limit: int = 0,
    filter: str | None = None,
    offset: int = 0,
) -> list[ChatMember]:
    """One page of chat members (see ``iter_chat_members`` for iteration)."""
    resolved = await self._resolve_chat_id(chat_id)
    page = limit if limit and limit > 0 else 200
    payload = await self._call(
        self._require_client().get_chat_members,
        resolved,
        filter,
        offset,
        page,
    )
    data = json.loads(payload)
    return [ChatMember._from_dict(member) for member in data["members"]]
