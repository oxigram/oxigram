"""`Client.post_story` — post a story on behalf of a business account."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ... import errors
from ...types import Story
from ._stories import business_owner, native_areas, native_privacy, story_media

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InputMedia, MessageEntity, StoryArea
    from .. import Client


async def post_story(
    self: Client,
    business_connection_id: str,
    content: InputMedia,
    active_period: int,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    areas: Iterable[StoryArea] | None = None,
    post_to_chat_page: bool = False,
    protect_content: bool = False,
) -> Story:
    """Post a story on behalf of a business account the bot manages, for
    everyone to see.

    Needs the connection's ``can_manage_stories`` right. Accounts post on
    their own profile with :meth:`Client.send_story`. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        content: The photo or video, as an :class:`~oxigram.types.InputMediaPhoto`
            or :class:`~oxigram.types.InputMediaVideo`. Its media can be a
            local file path, the ``file_id`` of a photo or video already on
            Telegram, or raw bytes or a binary file object; stories can't be
            posted from a URL. Its caption is used unless ``caption`` is given.
        active_period: How long the story stays up, in seconds: 6, 12, 24 or
            48 hours (``6 * 3600``, ``12 * 3600``, ``86400`` or ``2 * 86400``).
        caption: The story's caption, 0-2048 characters after parsing,
            replacing the one in ``content``.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it. ``caption`` is then sent verbatim.
        areas: Clickable areas to place on the story.
        post_to_chat_page: Keep the story on the account's profile after it
            expires.
        protect_content: Keep the story from being forwarded or saved.

    Returns:
        The posted story.

    Raises:
        ValueError: When ``content`` is not a photo or a video.
        ~oxigram.errors.OxigramError: When Telegram's reply carries no story.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        await app.post_story(connection_id, InputMediaPhoto("photo.jpg"), 86400)
        ```
    """
    owner = await business_owner(self, business_connection_id)
    value, thumb, meta = await story_media(self, content, caption, parse_mode, caption_entities)
    payload = await self._call(
        self._require_client().send_story,
        owner,
        value,
        thumb,
        meta,
        await native_privacy(self, None, None, None),
        active_period,
        post_to_chat_page,
        protect_content,
        await native_areas(self, areas),
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, payload)
