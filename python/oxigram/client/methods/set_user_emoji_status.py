"""`Client.set_user_emoji_status` — set the emoji status of a user."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def set_user_emoji_status(
    self: Client,
    user_id: int | str,
    emoji_status_custom_emoji_id: str | int | None = None,
    emoji_status_expiration_date: datetime | None = None,
) -> bool:
    """Set the emoji status of a user who let the bot manage it (through the
    Mini App method ``requestEmojiStatusAccess``).

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user: a numeric user id or a username (with or without
            ``@``).
        emoji_status_custom_emoji_id: The custom emoji to show as the status.
            ``None`` or ``""`` removes the status.
        emoji_status_expiration_date: When the status goes away. ``None`` to
            keep it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from datetime import datetime, timedelta

        await app.set_user_emoji_status(
            user_id,
            "5368324170671202286",
            emoji_status_expiration_date=datetime.now() + timedelta(days=1),
        )
        ```
    """
    emoji = int(emoji_status_custom_emoji_id) if emoji_status_custom_emoji_id else None
    return bool(
        await self._call(
            self._require_client().set_user_emoji_status,
            await self._resolve_chat_id(user_id),
            emoji,
            datetime_to_timestamp(emoji_status_expiration_date),
        )
    )
