"""`Client.edit_story` — change a story's media, caption or audience."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from ... import errors
from ...types import Story
from ._stories import business_owner, music_file_id, native_areas, native_privacy, story_media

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
    *,
    business_connection_id: str | None = None,
) -> Story:
    """Edit a story.

    Only what you pass changes; arguments left ``None`` keep the story's
    current media, caption, audience, areas and music.

    Args:
        chat_id: The chat that posted the story: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_id: The id of the story to edit.
        media: A new photo or video, as an
            :class:`~oxigram.types.InputMediaPhoto` or
            :class:`~oxigram.types.InputMediaVideo` (accepted as in
            :meth:`Client.send_story`). Its own caption is ignored: use
            ``caption`` to change the caption.
        caption: A new caption. An empty string removes it.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it. ``caption`` is then sent verbatim.
        privacy: Who may see the story from now on. ``allowed_users`` and
            ``disallowed_users`` are only used with it.
        allowed_users: The users who may see the story, with
            :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` (required
            then): numeric user ids or usernames.
        disallowed_users: Users to leave out of the audience: numeric user
            ids or usernames.
        areas: New clickable areas, replacing the current ones. An empty list
            removes them.
        music: A new audio to play with the story: an
            :class:`~oxigram.types.Audio` or the ``file_id`` of one already on
            Telegram.
        business_connection_id: Edit a story the bot posted on behalf of a
            business account it manages (see :meth:`Client.post_story`),
            through this connection; ``chat_id`` is then the account's user
            id. Needs the connection's ``can_manage_stories`` right. New in
            oxigram, past Pyrogram 2.0.106.

    Returns:
        The edited story.

    Raises:
        ValueError: When ``media`` is not a photo or a video, or ``privacy``
            is :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` without
            ``allowed_users``.
        TypeError: When ``media`` holds a file object opened in text mode.
        ~oxigram.errors.OxigramError: When Telegram's reply carries no story.

    Example:
        ```python
        from oxigram import enums

        await app.edit_story("me", story_id, caption="New caption")

        # Show it to close friends only
        await app.edit_story("me", story_id, privacy=enums.StoryPrivacy.CLOSE_FRIENDS)
        ```
    """
    if business_connection_id is not None:
        # caches the business account's peer, which chat_id names
        await business_owner(self, business_connection_id)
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
