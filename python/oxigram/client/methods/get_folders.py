"""`Client.get_folders` — the account's chat folders."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Folder

if TYPE_CHECKING:
    from .. import Client


async def get_folders(self: Client) -> list[Folder]:
    """Get the account's chat folders, in their order.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The folders, with the chats they pin, include and exclude.

    Example:
        ```python
        for folder in await app.get_folders():
            print(folder.id, folder.title, len(folder.included_chats))
        ```
    """
    payload = await self._call(self._require_client().get_folders)
    return [Folder._parse(self, data) for data in payload["folders"]]
