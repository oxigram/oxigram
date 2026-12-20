"""`Client.get_folder_invite_links` — the links that share a folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import FolderInviteLink

if TYPE_CHECKING:
    from .. import Client


async def get_folder_invite_links(self: Client, folder_id: int) -> list[FolderInviteLink]:
    """Get the links you made to a chat folder.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).

    Returns:
        The folder's links.

    Example:
        ```python
        for link in await app.get_folder_invite_links(folder.id):
            print(link.name, link.invite_link)
        ```
    """
    payload = await self._call(self._require_client().get_folder_invite_links, folder_id)
    return [FolderInviteLink._parse(self, data) for data in payload]
