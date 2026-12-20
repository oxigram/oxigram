"""`Client.create_group` — create a basic group."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_group(self: Client, title: str, users: int | str | Iterable[int | str]) -> Chat:
    """Create a basic group.

    User accounts only. You become its owner.

    Args:
        title: The group's title.
        users: The user to add, or an iterable of users: each a numeric user id
            or a username (with or without ``@``).

    Returns:
        The new group.

    Example:
        ```python
        group = await app.create_group("Weekend plans", ["username", user_id])
        ```
    """
    if isinstance(users, (int, str)):
        users = [users]
    resolved = [await self._resolve_chat_id(user) for user in users]
    return self._chat(await self._call(self._require_client().create_group, title, resolved))
