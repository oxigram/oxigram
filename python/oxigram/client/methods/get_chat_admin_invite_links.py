"""`Client.get_chat_admin_invite_links` — the invite links an admin made."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from ...types import ChatInviteLink
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def _links_page(
    client: Client,
    chat_id: int | str,
    admin_id: int | str,
    revoked: bool,
    limit: int,
    after: ChatInviteLink | None = None,
) -> dict[str, Any]:
    """One ``messages.getExportedChatInvites`` page:
    ``{"count", "invite_links"}``, starting after the link ``after``."""
    payload = await client._call(
        client._require_client().get_chat_admin_invite_links,
        await client._resolve_chat_id(chat_id),
        await client._resolve_chat_id(admin_id),
        revoked,
        limit,
        datetime_to_timestamp(after.date) if after else None,
        after.invite_link if after else None,
    )
    return json.loads(payload)


async def get_chat_admin_invite_links(
    self: Client,
    chat_id: int | str,
    admin_id: int | str,
    revoked: bool = False,
    limit: int = 0,
) -> AsyncIterator[ChatInviteLink]:
    """Iterate over the invite links ``admin_id`` made in a chat (the
    revoked ones with ``revoked``). ``limit`` 0 means all of them."""
    current = 0
    total = abs(limit) or (1 << 31) - 1
    page_size = min(100, total)
    last: ChatInviteLink | None = None
    while True:
        page = await _links_page(self, chat_id, admin_id, revoked, page_size, last)
        links = [ChatInviteLink(**data) for data in page["invite_links"]]
        if not links:
            return
        last = links[-1]
        for link in links:
            yield link
            current += 1
            if current >= total:
                return
