"""`Client.set_chat_member_tag` — set a group member's tag."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_member_tag(
    self: Client, chat_id: int | str, user_id: int | str, tag: str | None = None
) -> bool:
    """Set the tag of a regular member of a group or a supergroup: a title
    shown next to their name, as an administrator's custom title is.

    Needs the ``can_manage_tags`` administrator right
    (:attr:`~oxigram.types.ChatPrivileges.can_manage_tags`). New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The group or supergroup: a numeric chat id or a username
            (with or without ``@``).
        user_id: The member: a numeric user id or a username (with or
            without ``@``).
        tag: The new tag, 0-16 characters without emoji. Empty or left out,
            it removes the member's tag.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_chat_member_tag(chat_id, user_id, "Moderator")
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_chat_participant_rank,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(user_id),
            tag or "",
        )
    )
