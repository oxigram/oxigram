"""`Client.toggle_username` — show or hide one of several usernames."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def toggle_username(
    self: Client, username: str, active: bool, *, chat_id: int | str | None = None
) -> bool:
    """Show or hide one of the usernames of your account, or of a channel or supergroup.

    Accounts and chats can have several usernames: the editable one and
    collectible ones bought on Fragment. Active usernames show on the
    profile and find it. New in oxigram, past Pyrogram 2.0.106.

    Args:
        username: The username, without ``@``.
        active: ``True`` to show it, ``False`` to hide it.
        chat_id: The channel or supergroup whose username it is: a numeric chat
            id or a username (with or without ``@``). Left out (or ``"me"``),
            your account.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.toggle_username("collectible_name", False)

        await app.toggle_username("channel_alias", True, chat_id="my_channel")
        ```
    """
    resolved = (
        None
        if chat_id is None or chat_id in ("me", "self")
        else await self._resolve_chat_id(chat_id)
    )
    return bool(
        await self._call(
            self._require_client().toggle_username, username.lstrip("@"), active, resolved
        )
    )
