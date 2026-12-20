"""`Client.create_channel` — create a broadcast channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_channel(self: Client, title: str, description: str = "") -> Chat:
    """Create a broadcast channel.

    User accounts only. You become its owner.

    Args:
        title: The channel's title.
        description: The channel's description.

    Returns:
        The new channel.

    Example:
        ```python
        channel = await app.create_channel("oxigram news", "Release announcements")
        ```
    """
    return self._chat(
        await self._call(self._require_client().create_channel, title, description, False)
    )
