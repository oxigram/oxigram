"""Shared helpers of the chat folder methods."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from ...types import Folder

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client

_LINK = re.compile(r"^(?:https?://)?(?:www\.)?(?:t(?:elegram)?\.(?:me|dog)/addlist/)?([\w-]+)/?$")

# The folder settings `create_folder`/`edit_folder` take besides the title.
FLAGS = (
    "include_contacts",
    "include_non_contacts",
    "include_groups",
    "include_channels",
    "include_bots",
    "exclude_muted",
    "exclude_read",
    "exclude_archived",
)
CHATS = ("pinned_chats", "included_chats", "excluded_chats")


def invite_slug(invite_link: str) -> str:
    """The slug of a folder link (``https://t.me/addlist/<slug>``), or the
    slug itself."""
    match = _LINK.match(invite_link.strip())
    if match is None:
        raise ValueError(f"not a folder link: {invite_link!r}")
    return match.group(1)


async def find_folder(client: Client, folder_id: int) -> Folder:
    """The account's folder ``folder_id``."""
    for folder in await client.get_folders():
        if folder.id == folder_id:
            return folder
    raise ValueError(f"no folder with id {folder_id}")


async def save_folder(
    client: Client,
    folder_id: int,
    base: Folder | None,
    title: str | None,
    parse_mode: ParseMode | None,
    entities: list[MessageEntity] | None,
    changes: dict[str, Any],
) -> Folder:
    """Write folder ``folder_id``: ``base`` (the current folder, or none for
    a new one) with ``changes`` (``None`` values unchanged), and return it
    as Telegram has it now."""
    if title is not None:
        text, native_entities = await client._parse_text_entities(title, parse_mode, entities)
    else:
        text = base.title if base else ""
        native_entities = (
            [entity._to_native_dict() for entity in base.entities]
            if base and base.entities
            else None
        )
    folder: dict[str, Any] = {
        "title": text,
        "is_shareable": base.is_shareable if base else False,
        "animate_custom_emoji": changes.get("animate_custom_emoji"),
    }
    if folder["animate_custom_emoji"] is None:
        folder["animate_custom_emoji"] = base.animate_custom_emoji if base else True
    emoji = changes.get("emoji")
    folder["emoji"] = (emoji or None) if emoji is not None else (base.emoji if base else None)
    color = changes.get("color")
    folder["color"] = (
        (None if color < 0 else color) if color is not None else (base.color if base else None)
    )
    for name in FLAGS:
        value = changes.get(name)
        folder[name] = bool(value) if value is not None else bool(base and getattr(base, name))
    for name in CHATS:
        value = changes.get(name)
        if value is None:
            value = [chat.id for chat in getattr(base, name)] if base else []
        folder[name] = [await client._resolve_chat_id(chat_id) for chat_id in value]
    await client._call(client._require_client().update_folder, folder_id, folder, native_entities)
    return await find_folder(client, folder_id)
