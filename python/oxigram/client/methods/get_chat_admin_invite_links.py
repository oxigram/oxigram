"""`Client.get_chat_admin_invite_links` — the invite links an admin made."""

from __future__ import annotations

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
    return payload


async def get_chat_admin_invite_links(
    self: Client,
    chat_id: int | str,
    admin_id: int | str,
    revoked: bool = False,
    limit: int = 0,
) -> AsyncIterator[ChatInviteLink]:
    """Iterate over the invite links an administrator made in a chat.

    Links are fetched 100 at a time as you iterate. Active and revoked links
    are listed separately: pick which with ``revoked``.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        admin_id: The administrator who made the links: a numeric user id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.
        revoked: List the administrator's revoked links instead of the active
            ones.
        limit: How many links to yield at most. ``0``, the default, yields all
            of them.

    Yields:
        The administrator's invite links.

    Example:
        ```python
        async for link in app.get_chat_admin_invite_links(chat_id, "me"):
            print(link.invite_link, link.member_count)
        ```
    """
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
