"""`Client.block_user` — block a user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def block_user(self: Client, user_id: int | str) -> bool:
    """Block a user.

    A blocked user can no longer send you messages. Undo it with
    :meth:`Client.unblock_user`.

    Args:
        user_id: The user to block: a numeric user id or a username (with or
            without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.block_user("username")
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    return bool(await self._call(self._require_client().block_user, resolved, True))
