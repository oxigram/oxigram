"""`Client.set_chat_emoji_status` — set a channel's emoji status."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import EmojiStatus
    from .. import Client


async def set_chat_emoji_status(
    self: Client, chat_id: int | str, emoji_status: EmojiStatus | None = None
) -> bool:
    """Set or clear the emoji status of a channel.

    The emoji status is the custom emoji shown next to the channel's name.
    You must be an administrator that can change the channel's info, and
    the channel needs enough boosts. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or
            without ``@``).
        emoji_status: The status to show: a custom emoji, and optionally when
            it expires. ``None``, the default, clears the current status.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import EmojiStatus

        await app.set_chat_emoji_status(
            "my_channel", EmojiStatus(custom_emoji_id=5368324170671202286)
        )
        ```
    """
    status = emoji_status._to_dict() if emoji_status is not None else {}
    await self._call(
        self._require_client().set_chat_emoji_status,
        await self._resolve_chat_id(chat_id),
        status.get("custom_emoji_id"),
        status.get("until_date"),
    )
    return True
