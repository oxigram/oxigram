"""`Client.get_users` — fetch one or more users by id."""

from __future__ import annotations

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
    """Get one or more users.

    Pass one identifier to get one user, or an iterable of identifiers (such as
    a list or tuple) to get a list of users. Identifiers that belong to a group
    or channel instead of a user are left out of the list.

    Args:
        user_ids: The user, or an iterable of users, to get. Each is a numeric
            user id, a username (with or without ``@``), or ``"me"`` / ``"self"``
            for yourself.

    Returns:
        The user when ``user_ids`` is a single identifier, otherwise a list of
        the users found, in the order asked for.

    Raises:
        errors.PeerIdInvalid: When ``user_ids`` is a single identifier that
            doesn't belong to a user.

    Example:
        ```python
        me = await app.get_users("me")
        print(me.first_name)

        users = await app.get_users([user_id, "username"])
        for user in users:
            print(user.id, user.username)
        ```
    """
    single = isinstance(user_ids, (int, str))
    wanted = [user_ids] if isinstance(user_ids, (int, str)) else list(user_ids)
    ids = [await self._resolve_chat_id(user_id) for user_id in wanted]
    payload = await self._call(self._require_client().get_users, ids)
    users = [user for data in payload if (user := User._parse(self, data)) is not None]
    if not single:
        return users
    if not users:
        raise errors.PeerIdInvalid()
    return users[0]
