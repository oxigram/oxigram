"""`Client.get_connected_bots` — the bots that manage your business chats."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BusinessConnectedBot

if TYPE_CHECKING:
    from .. import Client


async def get_connected_bots(self: Client) -> list[BusinessConnectedBot]:
    """Get the bots connected to your business account.

    A connected bot reads and answers the private chats you let it manage.
    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Returns:
        The bots, with the chats they manage and their rights.

    Example:
        ```python
        for connected in await app.get_connected_bots():
            print(connected.bot.username, connected.rights.can_reply)
        ```
    """
    payload = await self._call(self._require_client().get_connected_bots)
    return [BusinessConnectedBot._parse(self, data) for data in payload]
