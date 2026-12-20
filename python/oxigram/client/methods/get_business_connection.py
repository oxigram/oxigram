"""`Client.get_business_connection` — a bot's connection to a business account."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BusinessConnection

if TYPE_CHECKING:
    from .. import Client


async def get_business_connection(self: Client, business_connection_id: str) -> BusinessConnection:
    """Get a connection between the bot and a Telegram Business account.

    For bots. New in oxigram (not in Pyrogram 2.0.106).

    Args:
        business_connection_id: The connection's id, from
            :attr:`~oxigram.types.Message.business_connection_id` or
            :attr:`~oxigram.types.BusinessConnection.id`.

    Returns:
        The connection, with the business account, the rights it gave the
        bot and whether it is still active.

    Example:
        ```python
        @app.on_business_message()
        async def business_message(client, message):
            connection = await client.get_business_connection(message.business_connection_id)
            print(connection.user.id, connection.rights)
        ```
    """
    data = await self._call(self._require_client().get_business_connection, business_connection_id)
    return BusinessConnection._parse(self, data)
