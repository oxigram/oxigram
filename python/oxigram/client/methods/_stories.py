"""What the story methods share: the native form of a story's media and
of who may see it."""

from __future__ import annotations

import json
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
) -> tuple[Any, Any | None, str]:
    """``(media, thumb, meta_json)`` for the core. The caption given
    replaces the descriptor's own."""
    kind = getattr(media, "_kind", "")
    if kind not in ("photo", "video"):
        raise ValueError(f"{type(media).__name__} is not a story: use InputMediaPhoto or Video")
    value, file_name = _normalize_media_input(media.media, None, kind)
    if caption is None:
        caption, parse_mode = media.caption or "", media.parse_mode
        caption_entities = media.caption_entities
    text, entities_json = await client._parse_text_entities(caption, parse_mode, caption_entities)
    meta = {
        **media._to_native_meta(),
        "file_name": file_name,
        "caption": text,
        "entities_json": entities_json,
    }
    return value, _normalize_thumb(getattr(media, "thumb", None)), json.dumps(meta)


async def privacy_json(
    client: Client,
    privacy: StoryPrivacy | None,
    allowed_users: Iterable[int | str] | None,
    disallowed_users: Iterable[int | str] | None,
) -> str:
    """Who may see a story, as the core's ``privacy`` JSON."""
    kind = StoryPrivacy(privacy or StoryPrivacy.PUBLIC)
    allowed = [await client._resolve_chat_id(user) for user in allowed_users or ()]
    disallowed = [await client._resolve_chat_id(user) for user in disallowed_users or ()]
    if kind is StoryPrivacy.SELECTED_USERS and not allowed:
        raise ValueError("StoryPrivacy.SELECTED_USERS needs allowed_users")
    return json.dumps(
        {"kind": kind.value, "allowed_users": allowed, "disallowed_users": disallowed}
    )


def stories_from(client: Client, payload: str) -> list[Story]:
    """The ``stories`` of a core page as Story objects."""
    from ...types import Story

    return [Story._parse(client, data) for data in json.loads(payload)["stories"]]


def reaction_json(reaction: str | int | None) -> str | None:
    """A reaction (an emoji, or a custom emoji id) as the core's JSON."""
    if reaction is None or reaction == "":
        return None
    if isinstance(reaction, int):
        return json.dumps({"custom_emoji_id": reaction})
    return json.dumps({"emoji": reaction})


async def areas_json(client: Client, areas: Iterable[StoryArea] | None) -> str | None:
    """A story's clickable areas as the core's JSON (None leaves them)."""
    if areas is None:
        return None
    from ...types import StoryAreaChannelPost

    listed = []
    for area in areas:
        data = area._to_dict()
        if isinstance(area, StoryAreaChannelPost):
            data["chat_id"] = await client._resolve_chat_id(area.chat_id)
        listed.append(data)
    return json.dumps(listed)


def music_file_id(music: Audio | str | None) -> str | None:
    """The audio a story plays, as its file id."""
    if music is None or isinstance(music, str):
        return music
    return music.file_id
