"""Stories (past Pyrogram 2.0.106): what a user or channel posted, as
`Client.get_stories` and friends return it, `Message.story` shares it and
`Client.on_story` reports it."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import MessageMediaType
from ..utils import timestamp_to_datetime
from .chat import Chat
from .formatted import Str
from .media import Audio, Video
from .message_entity import MessageEntity
from .object import Object
from .photo import Photo
from .service import Reaction
from .story_area import StoryArea
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode, StoryPrivacy
    from .input_media import InputMedia


class StoryViews(Object):
    """How a story was received: its views, forwards and reactions.

    Found in :attr:`Story.views`; :meth:`Client.get_stories_views` returns a
    list of these. New past Pyrogram 2.0.106, like stories.

    Attributes:
        views_count (int): How many times the story was viewed.
        forwards_count (int): How many times it was forwarded, when Telegram
            tells.
        reactions_count (int): How many reactions it got, when Telegram
            tells.
        reactions (list[Reaction]): The reactions it got, each with its
            count.
        recent_viewers (list[User]): Some of the latest viewers, for your own
            stories.
    """

    def __init__(
        self,
        *,
        views_count: int,
        forwards_count: int | None = None,
        reactions_count: int | None = None,
        reactions: list[Reaction] | None = None,
        recent_viewers: list[User] | None = None,
    ) -> None:
        self.views_count = views_count
        self.forwards_count = forwards_count
        self.reactions_count = reactions_count
        self.reactions = reactions
        self.recent_viewers = recent_viewers


def _chat(client: Client | None, data: Any) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


class Story(Update):
    """A story a user or channel posted.

    :meth:`Client.get_stories` and the other story methods return these,
    :attr:`~oxigram.types.Message.story` holds a story shared in a message,
    and :meth:`Client.on_story` handlers receive new and edited ones. New
    past Pyrogram 2.0.106.

    Not every story is complete: one that no longer exists has only ``id``,
    ``chat`` and ``is_deleted``; one Telegram left out of a list
    (``is_skipped``) has its dates and ``is_close_friends`` too, until
    fetched by id; and a story shared in a message whose story Telegram did
    not send along has only ``id`` and ``chat``. Fields a story doesn't have
    are ``None``.

    Attributes:
        id (int): The story's id, unique within its chat.
        chat (Chat): The user or channel that posted the story.
        from_user (User): The user who posted it, when Telegram names one
            (as in a channel's stories).
        sender_chat (Chat): The chat it was posted on behalf of, when Telegram
            names one.
        date (datetime): When it was posted.
        expire_date (datetime): When it expires and leaves the chat's active
            stories.
        media (MessageMediaType): The kind of media:
            :attr:`~oxigram.enums.MessageMediaType.PHOTO` or
            :attr:`~oxigram.enums.MessageMediaType.VIDEO`.
        photo (Photo): The photo, for a photo story.
        video (Video): The video, for a video story.
        caption (Str): The caption, with ``.html`` and ``.markdown`` forms
            like a message's text.
        caption_entities (list[MessageEntity]): The caption's formatting.
        is_pinned (bool): Whether it stays on the profile after it expires.
        is_public (bool): Whether everyone can see it.
        is_close_friends (bool): Whether only close friends can see it.
        is_contacts (bool): Whether only contacts can see it.
        is_selected_contacts (bool): Whether only some chosen contacts can
            see it.
        is_edited (bool): Whether it was edited.
        is_outgoing (bool): Whether you posted it.
        has_protected_content (bool): Whether it can't be forwarded or saved.
        views (StoryViews): Its views, forwards and reactions.
        sent_reaction (Reaction): Your reaction to it.
        forward_from (User): The user whose story this one reposts.
        forward_from_chat (Chat): The chat whose story this one reposts.
        forward_sender_name (str): The name of the reposted story's author,
            when Telegram gives only a name.
        forward_from_story_id (int): The id of the reposted story.
        areas (list[StoryArea]): Its clickable areas, of the kinds oxigram
            knows.
        music (Audio): The audio played with it.
        album_ids (list[int]): The ids of the story albums it's in.
        is_pinned_to_top (bool): Whether it's pinned to the top of the
            profile; only set on the stories
            :meth:`Client.get_pinned_stories` returns.
        is_deleted (bool): Whether the story no longer exists.
        is_skipped (bool): Whether Telegram left the story's details out of
            a list; fetch it by id to get them.
    """

    def __init__(
        self,
        *,
        id: int,
        chat: Chat | None = None,
        client: Client | None = None,
        **fields: Any,
    ) -> None:
        self._client = client
        self.id = id
        self.chat = chat
        self.from_user: User | None = fields.get("from_user")
        self.sender_chat: Chat | None = fields.get("sender_chat")
        self.date: datetime | None = fields.get("date")
        self.expire_date: datetime | None = fields.get("expire_date")
        self.media: MessageMediaType | None = fields.get("media")
        self.photo: Photo | None = fields.get("photo")
        self.video: Video | None = fields.get("video")
        self.caption: Str | None = fields.get("caption")
        self.caption_entities: list[MessageEntity] | None = fields.get("caption_entities")
        self.is_pinned: bool | None = fields.get("is_pinned")
        self.is_public: bool | None = fields.get("is_public")
        self.is_close_friends: bool | None = fields.get("is_close_friends")
        self.is_contacts: bool | None = fields.get("is_contacts")
        self.is_selected_contacts: bool | None = fields.get("is_selected_contacts")
        self.is_edited: bool | None = fields.get("is_edited")
        self.is_outgoing: bool | None = fields.get("is_outgoing")
        self.has_protected_content: bool | None = fields.get("has_protected_content")
        self.views: StoryViews | None = fields.get("views")
        self.sent_reaction: Reaction | None = fields.get("sent_reaction")
        self.forward_from: User | None = fields.get("forward_from")
        self.forward_from_chat: Chat | None = fields.get("forward_from_chat")
        self.forward_sender_name: str | None = fields.get("forward_sender_name")
        self.forward_from_story_id: int | None = fields.get("forward_from_story_id")
        self.areas: list[StoryArea] | None = fields.get("areas")
        self.music: Audio | None = fields.get("music")
        self.album_ids: list[int] | None = fields.get("album_ids")
        self.is_pinned_to_top: bool | None = fields.get("is_pinned_to_top")
        self.is_deleted: bool | None = fields.get("is_deleted")
        self.is_skipped: bool | None = fields.get("is_skipped")

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> Story:
        entities = [MessageEntity(**entity) for entity in data.get("entities") or []] or None
        caption = data.get("caption")
        media = data.get("media")
        video = data.get("video")
        views = data.get("views")
        reaction = data.get("sent_reaction")
        return cls(
            id=data["id"],
            chat=_chat(client, data.get("chat")),
            client=client,
            from_user=User._parse(client, data.get("from_user")),
            sender_chat=_chat(client, data.get("sender_chat")),
            date=timestamp_to_datetime(data.get("date")),
            expire_date=timestamp_to_datetime(data.get("expire_date")),
            media=MessageMediaType(media) if media in ("photo", "video") else None,
            photo=Photo._from_dict(data.get("photo")),
            video=Video(**video) if video else None,
            caption=Str._received(client, caption, entities) if caption else None,
            caption_entities=entities,
            is_pinned=data.get("is_pinned"),
            is_public=data.get("is_public"),
            is_close_friends=data.get("is_close_friends"),
            is_contacts=data.get("is_contacts"),
            is_selected_contacts=data.get("is_selected_contacts"),
            is_edited=data.get("is_edited"),
            is_outgoing=data.get("is_outgoing"),
            has_protected_content=data.get("has_protected_content"),
            views=_views(client, views),
            sent_reaction=Reaction(**reaction) if reaction else None,
            forward_from=User._parse(client, data.get("forward_from")),
            forward_from_chat=_chat(client, data.get("forward_from_chat")),
            forward_sender_name=data.get("forward_sender_name"),
            forward_from_story_id=data.get("forward_from_story_id"),
            areas=[
                area
                for item in data.get("areas") or []
                if (area := StoryArea._from_dict(item)) is not None
            ]
            or None,
            music=Audio(**music) if (music := data.get("music")) else None,
            album_ids=data.get("album_ids"),
            is_pinned_to_top=data.get("is_pinned_to_top"),
            is_deleted=data.get("is_deleted"),
            is_skipped=data.get("is_skipped"),
        )

    # -- bound methods ---------------------------------------------------------

    def _bound(self) -> tuple[Client, int]:
        if self._client is None:
            raise ConnectionError("this Story is not bound to a client")
        if self.chat is None or self.chat.id is None:
            raise ValueError("this story has no chat")
        return self._client, self.chat.id

    async def delete(self) -> bool:
        """Delete this story.

        A shortcut for :meth:`Client.delete_stories` with ``chat_id`` and
        ``story_ids`` filled in.

        Returns:
            ``True`` if the story was deleted, ``False`` if it wasn't.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.

        Example:
            ```python
            await story.delete()
            ```
        """
        client, chat_id = self._bound()
        return bool(await client.delete_stories(chat_id, self.id))

    async def edit(
        self,
        media: InputMedia | None = None,
        caption: str | None = None,
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        privacy: StoryPrivacy | None = None,
        allowed_users: list[int | str] | None = None,
        disallowed_users: list[int | str] | None = None,
        areas: list[StoryArea] | None = None,
        music: Audio | str | None = None,
    ) -> Story:
        """Edit this story.

        A shortcut for :meth:`Client.edit_story` with ``chat_id`` and
        ``story_id`` filled in. Only what you pass changes; arguments left
        ``None`` keep the story's current media, caption, audience, areas
        and music.

        Args:
            media: A new photo or video, as an
                :class:`~oxigram.types.InputMediaPhoto` or
                :class:`~oxigram.types.InputMediaVideo`. Its own caption is
                ignored: use ``caption`` to change the caption.
            caption: A new caption. An empty string removes it.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
                unless :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            privacy: Who may see the story from now on. ``allowed_users`` and
                ``disallowed_users`` are only used with it.
            allowed_users: The users who may see the story, with
                :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` (required
                then): numeric user ids or usernames.
            disallowed_users: Users to leave out of the audience: numeric user
                ids or usernames.
            areas: New clickable areas, replacing the current ones. An empty
                list removes them.
            music: A new audio to play with the story: an
                :class:`~oxigram.types.Audio` or the ``file_id`` of one
                already on Telegram.

        Returns:
            The edited story.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat, ``media`` is not a photo
                or a video, or ``privacy`` is
                :attr:`~oxigram.enums.StoryPrivacy.SELECTED_USERS` without
                ``allowed_users``.

        Example:
            ```python
            await story.edit(caption="New caption")
            ```
        """
        client, chat_id = self._bound()
        return await client.edit_story(
            chat_id,
            self.id,
            media=media,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            privacy=privacy,
            allowed_users=allowed_users,
            disallowed_users=disallowed_users,
            areas=areas,
            music=music,
        )

    async def edit_caption(
        self,
        caption: str,
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
    ) -> Story:
        """Replace this story's caption.

        A shortcut for :meth:`edit` (and so :meth:`Client.edit_story`) that
        changes only the caption.

        Args:
            caption: The new caption. An empty string removes it.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
                unless :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.

        Returns:
            The edited story.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.
        """
        return await self.edit(
            caption=caption, parse_mode=parse_mode, caption_entities=caption_entities
        )

    async def react(self, reaction: str | int | None = None) -> bool:
        """React to this story, or take your reaction back.

        A shortcut for :meth:`Client.send_story_reaction` with ``chat_id`` and
        ``story_id`` filled in. The reaction is added to your recently used
        reactions.

        Args:
            reaction: The reaction: an emoji (``str``) or the id of a custom
                emoji (``int``). ``None`` or an empty string takes your
                reaction back.

        Returns:
            ``True`` on success.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.

        Example:
            ```python
            await story.react("🔥")
            ```
        """
        client, chat_id = self._bound()
        return await client.send_story_reaction(chat_id, self.id, reaction)

    async def pin(self) -> bool:
        """Keep this story on the profile after it expires.

        A shortcut for :meth:`Client.pin_stories` with ``chat_id`` and
        ``story_ids`` filled in.

        Returns:
            ``True`` if the story changed, ``False`` if it didn't.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.
        """
        client, chat_id = self._bound()
        return bool(await client.pin_stories(chat_id, self.id))

    async def unpin(self) -> bool:
        """Stop keeping this story on the profile.

        A shortcut for :meth:`Client.unpin_stories` with ``chat_id`` and
        ``story_ids`` filled in. The story stays in the archive.

        Returns:
            ``True`` if the story changed, ``False`` if it didn't.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.
        """
        client, chat_id = self._bound()
        return bool(await client.unpin_stories(chat_id, self.id))

    async def export_link(self) -> str:
        """Get this story's t.me link.

        A shortcut for :meth:`Client.export_story_link` with ``chat_id`` and
        ``story_id`` filled in. Only stories of chats with a public username
        have a link.

        Returns:
            The story's link.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.
        """
        client, chat_id = self._bound()
        return await client.export_story_link(chat_id, self.id)

    async def forward(self, chat_id: int | str, **kwargs: Any) -> Any:
        """Share this story in a chat, as a message.

        A shortcut for :meth:`Client.forward_story` with ``from_chat_id`` and
        ``story_id`` filled in.

        Args:
            chat_id: The chat to send to: a numeric chat id, a username (with
                or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
                Messages.
            **kwargs: The other options of :meth:`Client.forward_story`, such
                as ``disable_notification`` or ``reply_to_message_id``.

        Returns:
            The sent message.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.

        Example:
            ```python
            await story.forward("me")
            ```
        """
        client, from_chat_id = self._bound()
        return await client.forward_story(chat_id, from_chat_id, self.id, **kwargs)

    async def read(self) -> bool:
        """Mark the chat's stories up to this one as seen.

        A shortcut for :meth:`Client.read_stories` with ``chat_id`` and
        ``max_id`` filled in.

        Returns:
            ``True`` if any story was newly marked as seen, ``False`` if none
            was.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat.
        """
        client, chat_id = self._bound()
        return bool(await client.read_stories(chat_id, self.id))

    async def download(self, file_name: str = "downloads/", **kwargs: Any) -> Any:
        """Download this story's photo or video.

        A shortcut for :meth:`Client.download_media` with the story's media
        filled in.

        Args:
            file_name: Where to save the file. A path ending in a separator
                (``/``, the default ``"downloads/"``) is a directory to save
                it in under its own name; anything else is the file's path.
            **kwargs: The other options of :meth:`Client.download_media`:
                ``in_memory``, ``block``, ``progress`` and ``progress_args``.

        Returns:
            The absolute path of the downloaded file; with ``in_memory``, the
            file as a :class:`io.BytesIO`. ``None`` if ``block`` is off or
            ``progress`` stopped the download.

        Raises:
            ConnectionError: When the story isn't bound to a client.
            ValueError: When the story has no chat, or no photo or video.

        Example:
            ```python
            path = await story.download()
            ```
        """
        client, _ = self._bound()
        media = self.photo or self.video
        if media is None:
            raise ValueError("this story has no media to download")
        return await client.download_media(media, file_name, **kwargs)


def _views(client: Client | None, views: dict[str, Any] | None) -> StoryViews | None:
    if not views:
        return None
    return StoryViews(
        views_count=views["views_count"],
        forwards_count=views.get("forwards_count"),
        reactions_count=views.get("reactions_count"),
        reactions=[Reaction(**item) for item in views.get("reactions") or []],
        recent_viewers=[
            user
            for item in views.get("recent_viewers") or []
            if (user := User._parse(client, item)) is not None
        ],
    )


class StoryInteraction(Object):
    """One entry of a story's viewer or reaction list.

    :meth:`Client.get_story_viewers` and :meth:`Client.get_story_reactions`
    yield these. New past Pyrogram 2.0.106, like stories.

    Attributes:
        type (str): What the entry is: ``"view"`` (``user`` saw the story at
            ``date``, maybe with a ``reaction``), ``"reaction"`` (``user`` or
            ``chat`` reacted), ``"forward"`` (``message`` forwarded the story
            to a public chat) or ``"repost"`` (``story`` reposted it).
        user (User): The user who viewed or reacted.
        chat (Chat): The chat that reacted, when a chat did.
        date (datetime): When the user viewed or reacted.
        reaction (Reaction): The reaction, if any.
        message (Message): The message that forwarded the story, for
            ``"forward"`` entries.
        story (Story): The story that reposted it, for ``"repost"`` entries.
        is_blocked (bool): Whether you blocked the viewer entirely.
        is_blocked_from_stories (bool): Whether you blocked the viewer from
            your stories.
    """

    def __init__(
        self,
        *,
        type: str,
        user: User | None = None,
        chat: Chat | None = None,
        date: datetime | None = None,
        reaction: Reaction | None = None,
        message: Any | None = None,
        story: Story | None = None,
        is_blocked: bool | None = None,
        is_blocked_from_stories: bool | None = None,
    ) -> None:
        self.type = type
        self.user = user
        self.chat = chat
        self.date = date
        self.reaction = reaction
        self.message = message
        self.story = story
        self.is_blocked = is_blocked
        self.is_blocked_from_stories = is_blocked_from_stories

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StoryInteraction:
        from .message import Message

        reaction = data.get("reaction")
        message = data.get("message")
        story = data.get("story")
        return cls(
            type=data["type"],
            user=User._parse(client, data.get("user")),
            chat=_chat(client, data.get("chat")),
            date=timestamp_to_datetime(data.get("date")),
            reaction=Reaction(**reaction) if reaction else None,
            message=Message._from_dict(client, message) if message else None,
            story=Story._parse(client, story) if story else None,
            is_blocked=data.get("is_blocked"),
            is_blocked_from_stories=data.get("is_blocked_from_stories"),
        )


class ReportOption(Object):
    """A reason to pick when reporting stories.

    Found in :attr:`ReportResult.options`. New past Pyrogram 2.0.106.

    Attributes:
        text (str): The reason, to show the user.
        option (bytes): What to pass back as the ``option`` of
            :meth:`Client.report_stories` to pick this reason.
    """

    def __init__(self, *, text: str, option: bytes) -> None:
        self.text = text
        self.option = option


class ReportResult(Object):
    """Telegram's answer to a report, from :meth:`Client.report_stories`.

    Reporting goes in steps: report again as ``type`` asks until it is
    ``"reported"``. New past Pyrogram 2.0.106.

    Attributes:
        type (str): What comes next: ``"choose_option"`` (report again with
            one of ``options``), ``"add_comment"`` (report again with
            ``option`` and a comment) or ``"reported"`` (done).
        title (str): The title to show above the options.
        options (list[ReportOption]): The reasons to choose from, for
            ``"choose_option"``.
        is_optional (bool): Whether the comment may be left empty, for
            ``"add_comment"``.
        option (bytes): The ``option`` to report again with, along with the
            comment, for ``"add_comment"``.
    """

    def __init__(
        self,
        *,
        type: str,
        title: str | None = None,
        options: list[ReportOption] | None = None,
        is_optional: bool | None = None,
        option: bytes | None = None,
    ) -> None:
        self.type = type
        self.title = title
        self.options = options
        self.is_optional = is_optional
        self.option = option

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> ReportResult:
        option = data.get("option")
        return cls(
            type=data["type"],
            title=data.get("title"),
            options=[
                ReportOption(text=item["text"], option=bytes(item["option"]))
                for item in data.get("options") or []
            ]
            or None,
            is_optional=data.get("is_optional"),
            option=bytes(option) if option is not None else None,
        )


class ChatStories(Object):
    """The active stories of one chat, as :meth:`Client.get_all_stories` yields them.

    New past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The user or channel that posted the stories.
        max_read_id (int): The id of the latest of these stories you have
            seen.
        stories (list[Story]): The chat's active stories.
    """

    def __init__(self, *, chat: Chat | None, max_read_id: int | None, stories: list[Story]) -> None:
        self.chat = chat
        self.max_read_id = max_read_id
        self.stories = stories

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ChatStories:
        return cls(
            chat=_chat(client, data.get("chat")),
            max_read_id=data.get("max_read_id"),
            stories=[Story._parse(client, story) for story in data.get("stories") or []],
        )


class StealthMode(Object):
    """The state of stealth mode, which lets a Premium account watch stories unseen.

    :meth:`Client.activate_stealth_mode` returns it. New past Pyrogram
    2.0.106.

    Attributes:
        active_until_date (datetime): When stealth mode turns off.
        cooldown_until_date (datetime): When stealth mode can be turned on
            again.
    """

    def __init__(
        self,
        *,
        active_until_date: datetime | None = None,
        cooldown_until_date: datetime | None = None,
    ) -> None:
        self.active_until_date = active_until_date
        self.cooldown_until_date = cooldown_until_date

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> StealthMode:
        return cls(
            active_until_date=timestamp_to_datetime(data.get("active_until_date")),
            cooldown_until_date=timestamp_to_datetime(data.get("cooldown_until_date")),
        )


class StoryAlbum(Object):
    """A named album of a chat's profile stories, with a photo or video cover.

    New past Pyrogram 2.0.106.

    Attributes:
        album_id (int): The album's id.
        title (str): The album's name.
        icon_photo (Photo): The album's cover, when it is a photo.
        icon_video (Video): The album's cover, when it is a video.
    """

    def __init__(
        self,
        *,
        album_id: int,
        title: str,
        icon_photo: Photo | None = None,
        icon_video: Video | None = None,
    ) -> None:
        self.album_id = album_id
        self.title = title
        self.icon_photo = icon_photo
        self.icon_video = icon_video

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> StoryAlbum:
        video = data.get("icon_video")
        return cls(
            album_id=data["album_id"],
            title=data.get("title") or "",
            icon_photo=Photo._from_dict(data.get("icon_photo")),
            icon_video=Video(**video) if video else None,
        )


class StoriesRead(Update):
    """An update telling that you saw a chat's stories, on any of your devices.

    :meth:`Client.on_stories_read` handlers receive these. New past Pyrogram
    2.0.106.

    Attributes:
        chat (Chat): The user or channel whose stories you saw.
        max_id (int): The id of the latest story you saw.
    """

    def __init__(self, *, chat: Chat | None, max_id: int, client: Client | None = None) -> None:
        self._client = client
        self.chat = chat
        self.max_id = max_id

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StoriesRead:
        return cls(chat=_chat(client, data.get("chat")), max_id=data["max_id"], client=client)


class StoryReactionUpdated(Update):
    """An update telling that someone reacted to a story.

    :meth:`Client.on_story_reaction` handlers receive these. With
    ``is_outgoing``, you reacted (on another device) to story ``story_id`` of
    ``chat``; otherwise ``user`` (or ``actor_chat``) reacted to one of your
    own stories, and ``chat`` is ``None``. New past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The user or channel whose story you reacted to; ``None``
            when someone reacted to your story.
        story_id (int): The id of the story.
        reaction (Reaction): The reaction; ``None`` when it was taken back
            (or was a paid reaction).
        user (User): The user who reacted to your story.
        actor_chat (Chat): The chat that reacted to your story, when a chat
            did.
        is_outgoing (bool): Whether you were the one who reacted.
    """

    def __init__(
        self,
        *,
        chat: Chat | None,
        story_id: int,
        reaction: Reaction | None,
        user: User | None = None,
        actor_chat: Chat | None = None,
        is_outgoing: bool = False,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.chat = chat
        self.story_id = story_id
        self.reaction = reaction
        self.user = user
        self.actor_chat = actor_chat
        self.is_outgoing = is_outgoing

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StoryReactionUpdated:
        reaction = data.get("reaction")
        return cls(
            chat=_chat(client, data.get("chat")),
            story_id=data["story_id"],
            reaction=Reaction(**reaction) if reaction else None,
            user=User._parse(client, data.get("user")),
            actor_chat=_chat(client, data.get("actor_chat")),
            is_outgoing=bool(data.get("is_outgoing")),
            client=client,
        )
