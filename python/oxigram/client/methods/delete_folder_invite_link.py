"""`Client.delete_folder_invite_link` — delete a link that shares a folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._folders import invite_slug

if TYPE_CHECKING:
    from .. import Client


async def delete_folder_invite_link(self: Client, folder_id: int, invite_link: str) -> bool:
    """Delete a link you made to a chat folder.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).
        invite_link: The link (``https://t.me/addlist/...``), or just its last
            part.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``invite_link`` isn't a folder link.

    Example:
        ```python
        await app.delete_folder_invite_link(folder.id, link.invite_link)
        ```
    """
    return bool(
        await self._call(
            self._require_client().delete_folder_invite_link, folder_id, invite_slug(invite_link)
        )
    )
