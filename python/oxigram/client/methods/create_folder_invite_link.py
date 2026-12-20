"""`Client.create_folder_invite_link` — make a link that shares a folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import FolderInviteLink

if TYPE_CHECKING:
    from .. import Client


async def create_folder_invite_link(
    self: Client, folder_id: int, chat_ids: list[int | str], name: str | None = None
) -> FolderInviteLink:
    """Make a link that adds a chat folder, and some of its chats, to another account.

    The folder becomes shareable: it can only list chats from then on. User
    accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).
        chat_ids: The chats the link adds: groups and channels of the folder,
            as chat ids or usernames.
        name: The link's name, only shown to you.

    Returns:
        The new link.

    Example:
        ```python
        link = await app.create_folder_invite_link(folder.id, ["my_channel"], name="Friends")
        print(link.invite_link)
        ```
    """
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    payload = await self._call(
        self._require_client().create_folder_invite_link, folder_id, resolved, name or ""
    )
    return FolderInviteLink._parse(self, payload)
