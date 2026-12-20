"""`Client.repost_story` — post someone's story again, credited to them."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ... import errors
from ...types import InputMediaPhoto, InputMediaVideo, Story
from ._stories import business_owner, native_areas, native_privacy, story_media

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
    *,
    business_connection_id: str | None = None,
) -> Story:
    """Repost someone's story as a story of your own, credited to them.

    The story's photo or video is posted again with its caption, unless you
    give a new one. A new ``caption`` or ``areas`` marks the repost as
    modified. The other arguments work as in :meth:`Client.send_story`.

    Args:
        chat_id: Where to post: ``"me"`` / ``"self"`` for your own stories, or
            a channel you may post stories in, by numeric chat id or username
            (with or without ``@``).
        from_chat_id: The user or channel that posted the original story: a
            numeric chat id or a username (with or without ``@``).
        story_id: The id of the story to repost.
        caption: A new caption, replacing the original's.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it. ``caption`` is then sent verbatim.
        period: How long the repost stays up, in seconds: 6, 12, 24 or 48
            hours. Telegram's default is 24 hours; the others need Premium.
        privacy: Who may see the repost. Everyone
            (:attr:`~oxigram.enums.StoryPrivacy.PUBLIC`) if omitted.
        allowed_users: The users who may see the repost, with
            :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` (required
            then): numeric user ids or usernames.
        disallowed_users: Users to leave out of the audience: numeric user
            ids or usernames.
        pinned: Keep the repost on the profile after it expires.
        protect_content: Keep the repost from being forwarded or saved.
        areas: Clickable areas to place on the repost.
        business_connection_id: Repost on behalf of a business account the
            bot manages, through this connection; ``chat_id`` is then the
            account's user id, and the story reposted must be one the bot
            posted for another account it manages. Needs both connections'
            ``can_manage_stories`` right. New in oxigram, past Pyrogram
            2.0.106.

    Returns:
        The posted story.

    Raises:
        ValueError: When the story no longer exists or has no photo or video
            to repost, or ``privacy`` is
            :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` without
            ``allowed_users``.
        ~oxigram.errors.OxigramError: When Telegram's reply carries no story.

    Example:
        ```python
        await app.repost_story("me", "username", story_id)
        ```
    """
    if business_connection_id is not None:
        # caches the business account's peer, which chat_id names
        await business_owner(self, business_connection_id)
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
        await native_privacy(self, privacy, allowed_users, disallowed_users),
        period,
        pinned,
        protect_content,
        await native_areas(self, areas),
        None,
        None,
        await self._resolve_chat_id(from_chat_id),
        story_id,
        modified,
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no story")
    return Story._parse(self, payload)
