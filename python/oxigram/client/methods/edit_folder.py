"""`Client.edit_folder` — change a chat folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._folders import find_folder, save_folder

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import Folder, MessageEntity
    from .. import Client


async def edit_folder(
    self: Client,
    folder_id: int,
    title: str | None = None,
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
    """Change a chat folder.

    Only what you pass changes; a list of chats replaces the folder's list.
    A shareable folder (one with links, or added from one) only lists
    chats: its include and exclude settings can't be set. User accounts
    only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).
        title: The folder's new name, 1-12 characters.
        parse_mode: How to parse ``title``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities (custom emoji) in ``title``, instead of
            parsing it with ``parse_mode``.
        emoji: The emoji of the folder's icon. An empty string restores the default icon.
        color: The color of the folder's tag, 0-6 (Telegram Premium, with
            folder tags on). ``-1`` removes the tag.
        animate_custom_emoji: Whether custom emoji in the name play.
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
        The folder as changed.

    Raises:
        ValueError: When the account has no folder with that id.

    Example:
        ```python
        await app.edit_folder(folder.id, "Team", excluded_chats=["noisy_group"])
        ```
    """
    base = await find_folder(self, folder_id)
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
    return await save_folder(self, folder_id, base, title, parse_mode, entities, changes)
