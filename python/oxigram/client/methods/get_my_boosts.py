"""`Client.get_my_boosts` — the account's boost slots."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import MyBoost

if TYPE_CHECKING:
    from .. import Client


async def get_my_boosts(self: Client) -> list[MyBoost]:
    """Get the account's boost slots and the chats they boost.

    User accounts only: Telegram Premium users have boost slots. New in
    oxigram, past Pyrogram 2.0.106.

    Returns:
        Every boost slot of the account, free ones included.

    Example:
        ```python
        for boost in await app.get_my_boosts():
            print(boost.slot, boost.chat.title if boost.chat else "free")
        ```
    """
    payload = await self._call(self._require_client().get_my_boosts)
    return [MyBoost._parse(self, data) for data in payload]
