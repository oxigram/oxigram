"""`Client.delete_contacts` — remove users from the contacts."""

from __future__ import annotations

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
    """Remove one or more users from your contacts.

    Args:
        user_ids: The user, or a list of users, to remove: each a numeric user
            id or a username (with or without ``@``).

    Returns:
        The removed user when ``user_ids`` is a single user, or the list of
        removed users when it is a list. ``None`` when none of them was a
        contact.

    Example:
        ```python
        await app.delete_contacts(user_id)

        await app.delete_contacts([user_id, "username"])
        ```
    """
    single = not isinstance(user_ids, list)
    wanted = [user_ids] if isinstance(user_ids, (int, str)) else user_ids
    ids = [await self._resolve_chat_id(user_id) for user_id in wanted]
    payload = await self._call(self._require_client().delete_contacts, ids)
    users = [user for data in payload if (user := User._parse(self, data))]
    if not users:
        return None
    return users[0] if single else users
