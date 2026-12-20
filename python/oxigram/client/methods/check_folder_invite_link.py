"""`Client.check_folder_invite_link` — what a folder link adds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import FolderInvite
from ._folders import invite_slug

if TYPE_CHECKING:
    from .. import Client


async def check_folder_invite_link(self: Client, invite_link: str) -> FolderInvite:
    """See which folder and chats a folder link adds, without adding them.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        invite_link: The link (``https://t.me/addlist/...``), or just its last
            part.

    Returns:
        The folder's name and chats, or for a folder you added from it, its
        id and the chats added since.

    Raises:
        ValueError: When ``invite_link`` isn't a folder link.

    Example:
        ```python
        invite = await app.check_folder_invite_link("https://t.me/addlist/abc")
        print(invite.title, [chat.title for chat in invite.chats])
        ```
    """
    payload = await self._call(
        self._require_client().check_folder_invite_link, invite_slug(invite_link)
    )
    return FolderInvite._parse(self, payload)
