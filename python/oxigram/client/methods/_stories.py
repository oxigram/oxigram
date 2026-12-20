"""What the story methods share: the native form of a story's media and
of who may see it."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode, StoryPrivacy
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import Audio, InputMedia, MessageEntity, Story, StoryArea
    from .. import Client


async def story_media(
    client: Client,
    media: InputMedia,
    caption: str | None,
    parse_mode: ParseMode | None,
    caption_entities: list[MessageEntity] | None,
) -> tuple[Any, Any | None, dict[str, Any]]:
    """``(media, thumb, meta)`` for the core. The caption given
    replaces the descriptor's own."""
    kind = getattr(media, "_kind", "")
    if kind not in ("photo", "video"):
        raise ValueError(f"{type(media).__name__} is not a story: use InputMediaPhoto or Video")
    value, file_name = _normalize_media_input(media.media, None, kind)
    if caption is None:
        caption, parse_mode = media.caption or "", media.parse_mode
        caption_entities = media.caption_entities
    text, parsed_entities = await client._parse_text_entities(caption, parse_mode, caption_entities)
    meta = {
        **media._to_native_meta(),
        "file_name": file_name,
        "caption": text,
        "entities": parsed_entities,
    }
    return value, _normalize_thumb(getattr(media, "thumb", None)), meta


async def native_privacy(
    client: Client,
    privacy: StoryPrivacy | None,
    allowed_users: Iterable[int | str] | None,
    disallowed_users: Iterable[int | str] | None,
) -> dict[str, Any]:
    """Who may see a story, as the core's ``privacy``."""
    kind = StoryPrivacy(privacy or StoryPrivacy.PUBLIC)
    allowed = [await client._resolve_chat_id(user) for user in allowed_users or ()]
    disallowed = [await client._resolve_chat_id(user) for user in disallowed_users or ()]
    if kind is StoryPrivacy.SELECTED_USERS and not allowed:
        raise ValueError("StoryPrivacy.SELECTED_USERS needs allowed_users")
    return {"kind": kind.value, "allowed_users": allowed, "disallowed_users": disallowed}


def stories_from(client: Client, page: dict[str, Any]) -> list[Story]:
    """The ``stories`` of a core page as Story objects."""
    from ...types import Story

    return [Story._parse(client, data) for data in page["stories"]]


def native_reaction(reaction: str | int | None) -> dict[str, Any] | None:
    """A reaction (an emoji, or a custom emoji id) as the core takes it."""
    if reaction is None or reaction == "":
        return None
    if isinstance(reaction, int):
        return {"custom_emoji_id": reaction}
    return {"emoji": reaction}


async def native_areas(
    client: Client, areas: Iterable[StoryArea] | None
) -> list[dict[str, Any]] | None:
    """A story's clickable areas as the core takes them (None leaves them)."""
    if areas is None:
        return None
    from ...types import StoryAreaChannelPost

    listed = []
    for area in areas:
        data = area._to_dict()
        if isinstance(area, StoryAreaChannelPost):
            data["chat_id"] = await client._resolve_chat_id(area.chat_id)
        listed.append(data)
    return listed


def music_file_id(music: Audio | str | None) -> str | None:
    """The audio a story plays, as its file id."""
    if music is None or isinstance(music, str):
        return music
    return music.file_id


async def business_owner(client: Client, business_connection_id: str) -> int:
    """The user id of the business account a bot's connection belongs to;
    looking it up also caches the account's peer."""
    connection = await client.get_business_connection(business_connection_id)
    user_id = connection.user.id if connection.user is not None else None
    if user_id is None:
        raise ValueError(f"business connection {business_connection_id!r} names no account")
    return user_id
