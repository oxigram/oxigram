"""`Client.send_story` — post a story."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ... import errors
from ...types import Story
from ._stories import music_file_id, native_areas, native_privacy, story_media

if TYPE_CHECKING:
    from ...enums import ParseMode, StoryPrivacy
    from ...types import Audio, InputMedia, MessageEntity, StoryArea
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
    areas: Iterable[StoryArea] | None = None,
    music: Audio | str | None = None,
    album_ids: Iterable[int] | None = None,
) -> Story:
    """Post a story.

    Stories are photos or videos shown on a profile for a limited time. You
    can post on your own profile or in a channel that lets you post stories
    (see :meth:`Client.get_chats_to_send_stories`).

    Args:
        chat_id: Where to post: ``"me"`` / ``"self"`` for your own stories, or
            a channel you may post stories in, by numeric chat id or username
            (with or without ``@``).
        media: The photo or video, as an :class:`~oxigram.types.InputMediaPhoto`
            or :class:`~oxigram.types.InputMediaVideo`. Its media can be a
            local file path, the ``file_id`` of a photo or video already on
            Telegram, or raw bytes or a binary file object; stories can't be
            posted from a URL. Its caption is used unless ``caption`` is given.
        caption: The story's caption, replacing the one in ``media``.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it. ``caption`` is then sent verbatim.
        period: How long the story stays up, in seconds: 6, 12, 24 or 48
            hours. Telegram's default is 24 hours; the others need Premium.
        privacy: Who may see the story. Everyone
            (:attr:`~oxigram.enums.StoryPrivacy.PUBLIC`) if omitted.
        allowed_users: The users who may see the story, with
            :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` (required
            then): numeric user ids or usernames.
        disallowed_users: Users to leave out of the audience, such as from a
            public or contacts-only story: numeric user ids or usernames.
        pinned: Keep the story on the profile after it expires. Turn it off
            to let it disappear.
        protect_content: Keep the story from being forwarded or saved.
        areas: Clickable areas to place on the story, such as a
            :class:`~oxigram.types.StoryAreaLink`, a
            :class:`~oxigram.types.StoryAreaLocation` or a
            :class:`~oxigram.types.StoryAreaSuggestedReaction`.
        music: An audio to play with the story: an
            :class:`~oxigram.types.Audio` or the ``file_id`` of one already on
            Telegram.
        album_ids: The ids of the story albums to add the story to.

    Returns:
        The posted story.

    Raises:
        ValueError: When ``media`` is not a photo or a video, or ``privacy``
            is :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` without
            ``allowed_users``.
        TypeError: When ``media`` holds a file object opened in text mode.
        ~oxigram.errors.OxigramError: When Telegram's reply carries no story.

    Example:
        ```python
        from oxigram import enums
        from oxigram.types import InputMediaPhoto, InputMediaVideo

        await app.send_story("me", InputMediaPhoto("photo.jpg"), caption="Hello!")

        # A video only your contacts see, gone after it expires
        await app.send_story(
            "me",
            InputMediaVideo("clip.mp4"),
            privacy=enums.StoryPrivacy.CONTACTS,
            pinned=False,
        )
        ```
    """
    value, thumb, meta = await story_media(self, media, caption, parse_mode, caption_entities)
    payload = await self._call(
        self._require_client().send_story,
        await self._resolve_chat_id(chat_id),
        value,
        thumb,
        meta,
        await native_privacy(self, privacy, allowed_users, disallowed_users),
        period,
        pinned,
        protect_content,
        await native_areas(self, areas),
        music_file_id(music),
        list(album_ids) if album_ids is not None else None,
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, payload)
