"""`Client.edit_chat_subscription_invite_link` — rename a paid invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def edit_chat_subscription_invite_link(
    self: Client,
    chat_id: int | str,
    invite_link: str,
    name: str | None = None,
) -> ChatInviteLink:
    """Change a subscription link of a channel.

    Only the name can change: a subscription's period and price stay as they
    were. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or without
            ``@``).
        invite_link: The invite link to edit, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.
        name: A new name for the link, shown to the chat's administrators.

    Returns:
        The edited invite link.

    Example:
        ```python
        link = await app.edit_chat_subscription_invite_link(
            chat_id, "https://t.me/+AbCdEf123", name="Supporters"
        )
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_chat_invite_link,
        resolved,
        invite_link,
        name,
    )
    return ChatInviteLink(**payload)
