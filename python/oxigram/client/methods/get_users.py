"""`Client.get_users` — fetch one or more users by id."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, overload

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


@overload
async def get_users(self: Client, user_ids: int) -> User: ...


@overload
async def get_users(self: Client, user_ids: list[int]) -> list[User]: ...


async def get_users(self: Client, user_ids: int | list[int]) -> User | list[User]:
    """Fetch one or more users by id.

    A single id returns one User; a list of ids returns a list
    (Pyrogram semantics).
    """
    single = not isinstance(user_ids, list)
    ids = [int(u) for u in user_ids] if isinstance(user_ids, list) else [int(user_ids)]
    payload = await self._call(self._require_client().get_users, ids)
    users = [User._from_dict(user) or User() for user in json.loads(payload)]
    if not single:
        return users
    if not users:
        raise errors.OxigramError(f"the native core returned no user for id {ids[0]}")
    return users[0]
