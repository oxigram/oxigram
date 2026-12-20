"""`Client.delete_chat_invite_link` — delete a revoked invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_invite_link(self: Client, chat_id: int | str, invite_link: str) -> bool:
    """Delete a revoked invite link of a chat.

    Only revoked links can be deleted: revoke it first with
    :meth:`Client.revoke_chat_invite_link`.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: The revoked invite link to delete, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.revoke_chat_invite_link(chat_id, "https://t.me/+AbCdEf123")
        await app.delete_chat_invite_link(chat_id, "https://t.me/+AbCdEf123")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().delete_chat_invite_link, resolved, invite_link)
    )
