"""`Client.apply_boost` — boost a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import MyBoost

if TYPE_CHECKING:
    from .. import Client


async def apply_boost(
    self: Client, chat_id: int | str, slots: list[int] | None = None
) -> list[MyBoost]:
    """Boost a chat from the account's boost slots.

    User accounts with Telegram Premium only. A slot that boosts another
    chat moves to this one, unless it's still cooling down. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to boost: a numeric chat id or a username (with or
            without ``@``).
        slots: The ids of the slots to boost it from, as
            :meth:`Client.get_my_boosts` lists them. Left out, a free slot is
            used.

    Returns:
        Every boost slot of the account, as they are after the boost.

    Example:
        ```python
        await app.apply_boost("channel")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().apply_boost,
        resolved,
        [int(slot) for slot in slots] if slots else None,
    )
    return [MyBoost._parse(self, data) for data in payload]
