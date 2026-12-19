"""`Client.send_story` — post a story."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ... import errors
from ...types import Story
from ._stories import privacy_json, story_media

if TYPE_CHECKING:
    from ...enums import ParseMode, StoryPrivacy
    from ...types import InputMedia, MessageEntity
    from .. import Client


async def send_story(
    self: Client,
    chat_id: int | str,
    media: InputMedia,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    period: int | None = None,
    privacy: StoryPrivacy | None = None,
    allowed_users: Iterable[int | str] | None = None,
    disallowed_users: Iterable[int | str] | None = None,
    pinned: bool = True,
    protect_content: bool = False,
) -> Story:
    """Post a story and return it.

    Parameters:
        chat_id: Where to post it: ``"me"`` for the account's own stories,
            or a channel it may post stories in.
        media: An :obj:`~oxigram.types.InputMediaPhoto` or
            :obj:`~oxigram.types.InputMediaVideo` (a path, bytes, a binary
            file or a ``file_id``; not a URL).
        caption: The caption, replacing the media's own.
        period: Seconds the story stays up: 6, 12, 24 (the default) or 48
            hours; other than 24 needs Premium.
        privacy: Who may see it (:obj:`~oxigram.enums.StoryPrivacy`, public
            by default).
        allowed_users: With ``SELECTED_USERS``, who may see it.
        disallowed_users: Users left out of a public or contacts story.
        pinned: Keep it on the profile after it expires.
        protect_content: Forbid forwarding and saving it.
    """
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
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, json.loads(payload))
