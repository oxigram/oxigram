"""`Client.edit_story` — change a story's media, caption or audience."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ... import errors
from ...types import Story
from ._stories import music_file_id, native_areas, native_privacy, story_media

if TYPE_CHECKING:
    from ...enums import ParseMode, StoryPrivacy
    from ...types import Audio, InputMedia, MessageEntity, StoryArea
    from .. import Client


async def edit_story(
    self: Client,
    chat_id: int | str,
    story_id: int,
    media: InputMedia | None = None,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    privacy: StoryPrivacy | None = None,
    allowed_users: Iterable[int | str] | None = None,
    disallowed_users: Iterable[int | str] | None = None,
    areas: Iterable[StoryArea] | None = None,
    music: Audio | str | None = None,
) -> Story:
    """Edit a story and return it. What is left None stays: ``media``
    swaps the photo or video, ``caption`` the caption (an empty one removes
    it), ``privacy`` (with its users) who may see it, ``areas`` the
    clickable areas (an empty list removes them), ``music`` the audio."""
    value: Any = None
    thumb: Any = None
    meta: dict[str, Any] | None = None
    if media is not None:
        value, thumb, meta = await story_media(self, media, None, None, None)
    text: str | None = None
    parsed_entities: list[dict[str, Any]] | None = None
    if caption is not None:
        text, parsed_entities = await self._parse_text_entities(
            caption, parse_mode, caption_entities
        )
    payload = await self._call(
        self._require_client().edit_story,
        await self._resolve_chat_id(chat_id),
        story_id,
        value,
        thumb,
        meta,
        text,
        parsed_entities,
        await native_privacy(self, privacy, allowed_users, disallowed_users)
        if privacy is not None
        else None,
        await native_areas(self, areas),
        music_file_id(music),
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, payload)
