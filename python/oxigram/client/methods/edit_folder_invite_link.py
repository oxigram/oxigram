"""`Client.edit_folder_invite_link` — change a link that shares a folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import FolderInviteLink
from ._folders import invite_slug

if TYPE_CHECKING:
    from .. import Client


async def edit_folder_invite_link(
    self: Client,
    folder_id: int,
    invite_link: str,
    chat_ids: list[int | str] | None = None,
    name: str | None = None,
) -> FolderInviteLink:
    """Rename a link to a chat folder, or change the chats it adds.

    Only what you pass changes. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).
        invite_link: The link (``https://t.me/addlist/...``), or just its last
            part.
        chat_ids: The chats the link adds from now on: groups and channels of
            the folder, as chat ids or usernames.
        name: The link's new name, only shown to you.

    Returns:
        The link as changed.

    Raises:
        ValueError: When ``invite_link`` isn't a folder link.

    Example:
        ```python
        await app.edit_folder_invite_link(folder.id, link.invite_link, name="Family")
        ```
    """
    resolved = (
        [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
        if chat_ids is not None
        else None
    )
    payload = await self._call(
        self._require_client().edit_folder_invite_link,
        folder_id,
        invite_slug(invite_link),
        resolved,
        name,
    )
    return FolderInviteLink._parse(self, payload)
