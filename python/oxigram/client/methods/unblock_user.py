"""`Client.unblock_user` — unblock a user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unblock_user(self: Client, user_id: int | str) -> bool:
    """Unblock a user blocked with :meth:`Client.block_user`.

    Args:
        user_id: The user to unblock: a numeric user id or a username (with or
            without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.unblock_user("username")
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    return bool(await self._call(self._require_client().block_user, resolved, False))
