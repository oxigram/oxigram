"""`Client.get_chat_members` — iterate over the members of a chat."""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from ...enums import ChatMembersFilter
from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client

_PAGE = 200


async def get_chat_members(
    self: Client,
    chat_id: int | str,
    query: str = "",
    limit: int = 0,
    filter: ChatMembersFilter = ChatMembersFilter.SEARCH,
) -> AsyncGenerator[ChatMember, None]:
    """Yield the members of a chat, up to ``limit`` (0: all). ``query``
    narrows the search, banned and restricted filters; basic groups ignore
    both and list everyone."""
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    served = 0
    offset = 0
    while served < total:
        payload = await self._call(
            self._require_client().get_chat_members,
            resolved,
            query,
            ChatMembersFilter(filter).value,
            offset,
            min(_PAGE, total - served),
        )
        members = json.loads(payload)["members"]
        if not members:
            return
        for member in members:
            yield ChatMember._from_dict(member)
            served += 1
            if served >= total:
                return
        offset += len(members)
