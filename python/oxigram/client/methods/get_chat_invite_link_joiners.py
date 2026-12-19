"""`Client.get_chat_invite_link_joiners` — the users who joined by a link."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from ...types import ChatJoiner
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def _joiners_page(
    client: Client,
    chat_id: int,
    invite_link: str | None,
    requested: bool,
    query: str | None,
    limit: int,
    offset_date: int = 0,
    offset_user: int | None = None,
) -> dict[str, Any]:
    """One ``messages.getChatInviteImporters`` page: ``{"count", "joiners"}``."""
    payload = await client._call(
        client._require_client().get_chat_invite_importers,
        chat_id,
        invite_link,
        requested,
        query,
        limit,
        offset_date,
        offset_user,
    )
    return json.loads(payload)


async def _joiners(
    client: Client,
    chat_id: int | str,
    limit: int,
    invite_link: str | None = None,
    requested: bool = False,
    query: str | None = None,
) -> AsyncIterator[ChatJoiner]:
    """Page through ``messages.getChatInviteImporters``, each page starting
    after the previous page's last joiner."""
    resolved = await client._resolve_chat_id(chat_id)
    current = 0
    total = abs(limit) or (1 << 31) - 1
    page_size = min(100, total)
    offset_date, offset_user = 0, None
    while True:
        page = await _joiners_page(
            client, resolved, invite_link, requested, query, page_size, offset_date, offset_user
        )
        joiners = [ChatJoiner(**data) for data in page["joiners"]]
        if not joiners:
            return
        last = joiners[-1]
        offset_date = datetime_to_timestamp(last.date) or 0
        offset_user = last.user.id if last.user else None
        for joiner in joiners:
            yield joiner
            current += 1
            if current >= total:
                return


async def get_chat_invite_link_joiners(
    self: Client, chat_id: int | str, invite_link: str, limit: int = 0
) -> AsyncIterator[ChatJoiner]:
    """Iterate over the users who joined a chat by ``invite_link``, latest
    first. ``limit`` 0 means all of them."""
    async for joiner in _joiners(self, chat_id, limit, invite_link=invite_link):
        yield joiner
