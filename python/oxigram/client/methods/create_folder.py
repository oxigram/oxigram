"""`Client.create_folder` — make a chat folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._folders import save_folder

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import Folder, MessageEntity
    from .. import Client


async def create_folder(
    self: Client,
    title: str,
    *,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    emoji: str | None = None,
    color: int | None = None,
    animate_custom_emoji: bool | None = None,
    pinned_chats: list[int | str] | None = None,
    included_chats: list[int | str] | None = None,
    excluded_chats: list[int | str] | None = None,
    include_contacts: bool | None = None,
    include_non_contacts: bool | None = None,
    include_groups: bool | None = None,
    include_channels: bool | None = None,
    include_bots: bool | None = None,
    exclude_muted: bool | None = None,
    exclude_read: bool | None = None,
    exclude_archived: bool | None = None,
) -> Folder:
    """Make a chat folder.

    A folder shows the kinds of chats it includes and the chats listed in
    ``included_chats``, less the ones it leaves out. User accounts only.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        title: The folder's name, 1-12 characters.
        parse_mode: How to parse ``title``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities (custom emoji) in ``title``, instead of
            parsing it with ``parse_mode``.
        emoji: The emoji of the folder's icon. Left out, the default icon.
        color: The color of the folder's tag, 0-6 (Telegram Premium, with
            folder tags on). Left out, no tag.
        animate_custom_emoji: Whether custom emoji in the name play. They do
            unless this is ``False``.
        pinned_chats: The chats pinned at the top of the folder: chat ids or
            usernames.
        included_chats: The chats always in the folder.
        excluded_chats: The chats never in the folder.
        include_contacts: Show the chats with contacts.
        include_non_contacts: Show the chats with other users.
        include_groups: Show groups.
        include_channels: Show channels.
        include_bots: Show the chats with bots.
        exclude_muted: Leave out muted chats.
        exclude_read: Leave out the chats with no unread messages.
        exclude_archived: Leave out archived chats.

    Returns:
        The new folder.

    Raises:
        ValueError: When the account has no folder id left.

    Example:
        ```python
        folder = await app.create_folder(
            "Work", emoji="💼", included_chats=["my_team"], include_groups=True
        )
        print(folder.id)
        ```
    """
    used = {folder.id for folder in await self.get_folders()}
    folder_id = next((i for i in range(2, 256) if i not in used), None)
    if folder_id is None:
        raise ValueError("every folder id is taken")
    changes = {
        "emoji": emoji,
        "color": color,
        "animate_custom_emoji": animate_custom_emoji,
        "pinned_chats": pinned_chats,
        "included_chats": included_chats,
        "excluded_chats": excluded_chats,
        "include_contacts": include_contacts,
        "include_non_contacts": include_non_contacts,
        "include_groups": include_groups,
        "include_channels": include_channels,
        "include_bots": include_bots,
        "exclude_muted": exclude_muted,
        "exclude_read": exclude_read,
        "exclude_archived": exclude_archived,
    }
    return await save_folder(self, folder_id, None, title, parse_mode, entities, changes)
