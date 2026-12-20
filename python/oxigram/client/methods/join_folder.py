"""`Client.join_folder` — add a folder from its link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._folders import invite_slug

if TYPE_CHECKING:
    from .. import Client


async def join_folder(
    self: Client, invite_link: str, chat_ids: list[int | str] | None = None
) -> bool:
    """Add a chat folder from its link, and join its chats.

    For a folder you already added from the link, it joins the chats
    added to it since. User accounts only. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        invite_link: The link (``https://t.me/addlist/...``), or just its last
            part.
        chat_ids: The chats of the folder to join, as chat ids or usernames.
            Left out, every chat :meth:`Client.check_folder_invite_link` lists.

    Returns:
        ``True`` on success, ``False`` when there was no chat to join.

    Raises:
        ValueError: When ``invite_link`` isn't a folder link.

    Example:
        ```python
        await app.join_folder("https://t.me/addlist/abc")
        ```
    """
    slug = invite_slug(invite_link)
    if chat_ids is None:
        invite = await self.check_folder_invite_link(slug)
        chat_ids = [chat.id for chat in invite.chats if chat.id is not None]
    if not chat_ids:
        return False
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    await self._call(self._require_client().join_folder, slug, resolved)
    return True
