"""`Client.delete_contacts` — remove users from the contacts."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, overload

from ...types import User

if TYPE_CHECKING:
    from .. import Client


@overload
async def delete_contacts(self: Client, user_ids: int | str) -> User | None: ...


@overload
async def delete_contacts(self: Client, user_ids: list[int | str]) -> list[User] | None: ...


async def delete_contacts(
    self: Client, user_ids: int | str | list[int | str]
) -> User | list[User] | None:
    """Remove one user from the contacts, or a list of them. Returns the
    removed user(s), or ``None`` when none was a contact."""
    single = not isinstance(user_ids, list)
    wanted = [user_ids] if isinstance(user_ids, (int, str)) else user_ids
    ids = [await self._resolve_chat_id(user_id) for user_id in wanted]
    payload = await self._call(self._require_client().delete_contacts, ids)
    users = [user for data in json.loads(payload) if (user := User._parse(self, data))]
    if not users:
        return None
    return users[0] if single else users
