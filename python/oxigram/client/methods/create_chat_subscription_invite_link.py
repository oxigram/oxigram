"""`Client.create_chat_subscription_invite_link` — create a paid invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def create_chat_subscription_invite_link(
    self: Client,
    chat_id: int | str,
    subscription_period: int,
    subscription_price: int,
    name: str | None = None,
) -> ChatInviteLink:
    """Create a subscription link to a channel: users who join through it pay
    Telegram Stars every period to stay.

    You need to be an administrator allowed to invite users. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or without
            ``@``).
        subscription_period: How long a subscription lasts, in seconds;
            Telegram takes only 2592000 (30 days).
        subscription_price: The Telegram Stars a member pays each period, 1 to
            10000.
        name: A name for the link, shown to the chat's administrators.

    Returns:
        The new invite link.

    Example:
        ```python
        link = await app.create_chat_subscription_invite_link(
            chat_id, subscription_period=2592000, subscription_price=50, name="Members"
        )
        print(link.invite_link)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_chat_invite_link,
        resolved,
        name,
        subscription_period=subscription_period,
        subscription_price=subscription_price,
    )
    return ChatInviteLink(**payload)
