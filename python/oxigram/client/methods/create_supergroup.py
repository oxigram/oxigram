"""`Client.create_supergroup` — create a supergroup."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_supergroup(self: Client, title: str, description: str = "") -> Chat:
    """Create a supergroup (user accounts only)."""
    return self._chat(
        await self._call(self._require_client().create_channel, title, description, True)
    )
