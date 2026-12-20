"""`Client.promote_chat_member` — promote (or demote) a member."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatPrivileges

if TYPE_CHECKING:
    from .. import Client


async def promote_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    privileges: ChatPrivileges | None = None,
) -> bool:
    """Promote a member to administrator, or demote one.

    In supergroups and channels the member gets exactly the rights
    ``privileges`` grants; granting none demotes them. Basic groups have no
    separate admin rights: any right granted (other than ``can_manage_chat``
    and the topic and story rights) makes the member an administrator, none
    demotes them. You need the right to add administrators.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        user_id: The member to promote: a numeric user id or a username (with
            or without ``@``).
        privileges: The administrator rights to grant. Omitted, a default
            :class:`~oxigram.types.ChatPrivileges` is used, which grants only
            ``can_manage_chat``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import ChatPrivileges

        await app.promote_chat_member(
            chat_id,
            user_id,
            ChatPrivileges(can_delete_messages=True, can_restrict_members=True),
        )

        # Demote
        await app.promote_chat_member(chat_id, user_id, ChatPrivileges(can_manage_chat=False))
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    if privileges is None:
        privileges = ChatPrivileges()
    await self._call(
        self._require_client().promote_chat_member,
        resolved,
        resolved_user,
        privileges._to_dict(),
    )
    return True
