"""`Client.leave_folder` — remove a folder added from a link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._folders import find_folder

if TYPE_CHECKING:
    from .. import Client


async def leave_folder(self: Client, folder_id: int, keep_chats: bool = True) -> bool:
    """Remove a chat folder you added from a link, and maybe leave its chats.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`, or
            :attr:`FolderInvite.folder_id`).
        keep_chats: Stay in the folder's chats, the default. ``False`` also
            leaves every chat the folder lists.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``keep_chats`` is ``False`` and the account has no
            folder with that id.

    Example:
        ```python
        await app.leave_folder(folder.id, keep_chats=False)
        ```
    """
    chat_ids: list[int] = []
    if not keep_chats:
        folder = await find_folder(self, folder_id)
        chat_ids = [
            chat.id
            for chat in [*folder.pinned_chats, *folder.included_chats]
            if chat.id is not None
        ]
    await self._call(self._require_client().leave_folder, folder_id, chat_ids)
    return True
