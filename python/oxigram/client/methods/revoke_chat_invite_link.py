"""`Client.revoke_chat_invite_link` — revoke an invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def revoke_chat_invite_link(
    self: Client, chat_id: int | str, invite_link: str
) -> ChatInviteLink:
    """Revoke an invite link of a chat, so nobody can join through it any more.

    Revoking the chat's primary link also creates a new primary link. A revoked
    link can then be deleted with :meth:`Client.delete_chat_invite_link`.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: The invite link to revoke, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.

    Returns:
        The new primary link when the primary link was revoked, otherwise the
        revoked link.

    Example:
        ```python
        link = await app.revoke_chat_invite_link(chat_id, "https://t.me/+AbCdEf123")
        print(link.is_revoked)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_chat_invite_link, resolved, invite_link, revoked=True
    )
    return ChatInviteLink(**payload)
