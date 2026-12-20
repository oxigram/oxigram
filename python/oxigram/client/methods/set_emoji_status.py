"""`Client.set_emoji_status` — set the account's emoji status."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import EmojiStatus
    from .. import Client


async def set_emoji_status(self: Client, emoji_status: EmojiStatus | None = None) -> bool:
    """Set or clear your account's emoji status.

    The emoji status is the custom emoji shown next to your name. It needs a
    Telegram Premium account.

    Args:
        emoji_status: The status to show: a custom emoji, and optionally when it
            expires. ``None``, the default, clears the current status.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from datetime import datetime, timedelta

        from oxigram.types import EmojiStatus

        await app.set_emoji_status(EmojiStatus(custom_emoji_id=5368324170671202286))

        # For one hour
        await app.set_emoji_status(
            EmojiStatus(
                custom_emoji_id=5368324170671202286,
                until_date=datetime.now() + timedelta(hours=1),
            )
        )

        # Clear it
        await app.set_emoji_status()
        ```
    """
    status = emoji_status._to_dict() if emoji_status is not None else {}
    await self._call(
        self._require_client().set_emoji_status,
        status.get("custom_emoji_id"),
        status.get("until_date"),
    )
    return True
