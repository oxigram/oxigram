"""`Client.set_chat_permissions` — set the default member permissions of a group."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat, ChatPermissions

if TYPE_CHECKING:
    from .. import Client


async def set_chat_permissions(
    self: Client, chat_id: int | str, permissions: ChatPermissions
) -> Chat:
    """Set what members of a group may do by default.

    These permissions apply to every member who has no restrictions of their
    own (see :meth:`Client.restrict_chat_member`). A right left unset is not
    granted (see :class:`~oxigram.types.ChatPermissions`).

    Args:
        chat_id: The group or supergroup: a numeric chat id or a username (with
            or without ``@``).
        permissions: What members may do.

    Returns:
        The chat.

    Example:
        ```python
        from oxigram.types import ChatPermissions

        # Text and media only
        await app.set_chat_permissions(
            chat_id,
            ChatPermissions(can_send_messages=True, can_send_media_messages=True),
        )
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().set_chat_permissions,
        resolved,
        permissions._to_dict(),
    )
    return self._chat(payload)
