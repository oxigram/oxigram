"""`Client.get_giveaway_info` — whether you take part in or won a giveaway."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import GiveawayInfo

if TYPE_CHECKING:
    from .. import Client


async def get_giveaway_info(self: Client, chat_id: int | str, message_id: int) -> GiveawayInfo:
    """Get whether you take part in a giveaway, or whether you won it once
    it finished.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the giveaway message is in: a numeric chat id or a
            username (with or without ``@``).
        message_id: The id of the giveaway message, or of the message
            announcing its winners.

    Returns:
        What you can know of the giveaway.

    Example:
        ```python
        info = await app.get_giveaway_info("my_channel", 42)
        if info.is_completed and info.is_winner:
            print("Won", info.gift_code or info.prize_star_count)
        ```
    """
    payload = await self._call(
        self._require_client().get_giveaway_info,
        await self._resolve_chat_id(chat_id),
        message_id,
    )
    return GiveawayInfo._from_dict(payload)
