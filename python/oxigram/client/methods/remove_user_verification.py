"""`Client.remove_user_verification` — take back the bot's verification of a user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def remove_user_verification(self: Client, user_id: int | str) -> bool:
    """Remove the verification the bot's organization gave a user with
    :meth:`Client.verify_user`.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user: a numeric user id or a username (with or without
            ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.remove_user_verification("username")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_custom_verification,
            await self._resolve_chat_id(user_id),
            False,
        )
    )
