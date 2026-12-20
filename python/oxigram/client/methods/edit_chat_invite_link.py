"""`Client.edit_chat_invite_link` — edit an invite link."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import ChatInviteLink
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def edit_chat_invite_link(
    self: Client,
    chat_id: int | str,
    invite_link: str,
    name: str | None = None,
    expire_date: datetime | None = None,
    member_limit: int | None = None,
    creates_join_request: bool | None = None,
) -> ChatInviteLink:
    """Change an additional invite link of a chat.

    Arguments left out keep their current value.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: The invite link to edit, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.
        name: A new name for the link, shown to the chat's administrators.
        expire_date: When the link stops working.
        member_limit: How many users can join through the link at most.
        creates_join_request: Whether users who open the link send a request
            to join, which an administrator approves or declines, instead of
            joining directly.

    Returns:
        The edited invite link.

    Example:
        ```python
        link = await app.edit_chat_invite_link(
            chat_id, "https://t.me/+AbCdEf123", name="Members", member_limit=50
        )
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_chat_invite_link,
        resolved,
        invite_link,
        name,
        datetime_to_timestamp(expire_date),
        member_limit,
        creates_join_request,
    )
    return ChatInviteLink(**payload)
