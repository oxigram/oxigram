"""`Client.repost_story` — post someone's story again, credited to them."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ... import errors
from ...types import InputMediaPhoto, InputMediaVideo, Story
from ._stories import areas_json, privacy_json, story_media

if TYPE_CHECKING:
    from ...enums import ParseMode, StoryPrivacy
    from ...types import MessageEntity, StoryArea
    from .. import Client


async def repost_story(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    story_id: int,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    period: int | None = None,
    privacy: StoryPrivacy | None = None,
    allowed_users: Iterable[int | str] | None = None,
    disallowed_users: Iterable[int | str] | None = None,
    pinned: bool = True,
    protect_content: bool = False,
    areas: Iterable[StoryArea] | None = None,
) -> Story:
    """Repost a story of ``from_chat_id`` as a story of ``chat_id``
    (``"me"`` or a channel), credited to the original. A new ``caption`` or
    ``areas`` mark it as modified; the rest is as in :meth:`send_story`.

    Raises:
        ValueError: the story is gone, or has no photo or video to repost.
    """
    original = await self.get_stories(from_chat_id, story_id)
    if not isinstance(original, Story) or original.is_deleted:
        raise ValueError(f"story {story_id} no longer exists")
    if original.photo is not None:
        media: InputMediaPhoto | InputMediaVideo = InputMediaPhoto(original.photo.file_id)
    elif original.video is not None:
        media = InputMediaVideo(original.video.file_id)
    else:
        raise ValueError(f"story {story_id} has no photo or video to repost")
    modified = caption is not None or areas is not None
    if caption is None:
        caption, parse_mode = original.caption or "", None
        caption_entities = original.caption_entities
    value, thumb, meta = await story_media(self, media, caption, parse_mode, caption_entities)
    payload = await self._call(
        self._require_client().send_story,
        await self._resolve_chat_id(chat_id),
        value,
        thumb,
        meta,
        await privacy_json(self, privacy, allowed_users, disallowed_users),
        period,
        pinned,
        protect_content,
        await areas_json(self, areas),
        None,
        None,
        await self._resolve_chat_id(from_chat_id),
        story_id,
        modified,
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, json.loads(payload))
