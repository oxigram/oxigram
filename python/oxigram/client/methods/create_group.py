"""`Client.create_group` — create a basic group."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_group(self: Client, title: str, users: int | str | Iterable[int | str]) -> Chat:
    """Create a basic group with one user or several (user accounts only)."""
    if isinstance(users, (int, str)):
        users = [users]
    resolved = [await self._resolve_chat_id(user) for user in users]
    return self._chat(await self._call(self._require_client().create_group, title, resolved))
