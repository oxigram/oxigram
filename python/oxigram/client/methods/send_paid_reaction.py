"""`Client.send_paid_reaction` — react to a channel post with Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def send_paid_reaction(
    self: Client,
    chat_id: int | str,
    message_id: int,
    star_count: int,
    anonymous: bool | None = None,
) -> bool:
    """Add a paid reaction to a channel post, paying the channel in Telegram Stars.

    Paid reactions add up: each call adds ``star_count`` Stars to yours.
    The channel must allow paid reactions. User accounts only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel the post is in: a numeric chat id or a username
            (with or without ``@``).
        message_id: The id of the post to react to.
        star_count: How many Telegram Stars to add, 1 to 10000.
        anonymous: ``True`` to leave your name out of the post's top
            reactors, ``False`` to show it. Left out, your last choice holds.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.send_paid_reaction("my_channel", 42, 5)
        ```
    """
    return bool(
        await self._call(
            self._require_client().send_paid_reaction,
            await self._resolve_chat_id(chat_id),
            message_id,
            star_count,
            anonymous,
        )
    )
