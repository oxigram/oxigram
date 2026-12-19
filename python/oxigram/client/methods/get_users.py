"""`Client.get_users` — fetch one or more users by id."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING, overload

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


@overload
async def get_users(self: Client, user_ids: int | str) -> User: ...


@overload
async def get_users(
    self: Client, user_ids: list[int | str] | tuple[int | str, ...]
) -> list[User]: ...


async def get_users(self: Client, user_ids: int | str | Iterable[int | str]) -> User | list[User]:
    """Fetch users by id, username or ``"me"``: one User for a single
    identifier, a list for an iterable of them."""
    single = isinstance(user_ids, (int, str))
    wanted = [user_ids] if isinstance(user_ids, (int, str)) else list(user_ids)
    ids = [await self._resolve_chat_id(user_id) for user_id in wanted]
    payload = await self._call(self._require_client().get_users, ids)
    users = [user for data in json.loads(payload) if (user := User._parse(self, data)) is not None]
    if not single:
        return users
    if not users:
        raise errors.PeerIdInvalid()
    return users[0]
