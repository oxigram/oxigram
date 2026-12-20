"""`Client.get_nearby_chats` — the groups near a location."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def get_nearby_chats(self: Client, latitude: float, longitude: float) -> list[Chat]:
    """Get the groups near a location.

    User accounts only.

    Args:
        latitude: The location's latitude.
        longitude: The location's longitude.

    Returns:
        The groups near the location. Each chat's ``distance`` is how far it is,
        in meters.

    Example:
        ```python
        for chat in await app.get_nearby_chats(51.5007, -0.1246):
            print(chat.title, chat.distance)
        ```
    """
    payload = await self._call(self._require_client().get_nearby_chats, latitude, longitude)
    return [self._chat(chat) for chat in payload]
