"""`Client.reorder_usernames` — change the order of the active usernames."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def reorder_usernames(
    self: Client, usernames: list[str], *, chat_id: int | str | None = None
) -> bool:
    """Reorder the active usernames of your account, or of a channel or supergroup.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        usernames: Every active username, without ``@``, in the new order
            (:attr:`Chat.active_usernames` lists them).
        chat_id: The channel or supergroup whose usernames they are: a numeric
            chat id or a username (with or without ``@``). Left out (or
            ``"me"``), your account.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.reorder_usernames(["main_name", "collectible_name"])
        ```
    """
    resolved = (
        None
        if chat_id is None or chat_id in ("me", "self")
        else await self._resolve_chat_id(chat_id)
    )
    return bool(
        await self._call(
            self._require_client().reorder_usernames,
            [username.lstrip("@") for username in usernames],
            resolved,
        )
    )
