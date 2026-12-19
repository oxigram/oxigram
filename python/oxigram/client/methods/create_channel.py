"""`Client.create_channel` — create a broadcast channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_channel(self: Client, title: str, description: str = "") -> Chat:
    """Create a broadcast channel (user accounts only)."""
    return self._chat(
        await self._call(self._require_client().create_channel, title, description, False)
    )
