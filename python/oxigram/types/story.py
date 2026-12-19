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
    """How a story was received: views, forwards, reactions (each with its
    count) and, for one's own stories, some recent viewers."""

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
    """A story a user or channel (``chat``) posted.

    ``media`` is a photo or a video. A story that no longer exists has only
    ``id``, ``chat`` and ``is_deleted``; one Telegram left out of a list
    (``is_skipped``) only its dates too, until fetched by id. A story shared
    in a message whose story Telegram did not send along has only ``id`` and
    ``chat``.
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
            caption=Str(caption).init(entities or []) if caption else None,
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
        """Delete this story; see :meth:`Client.delete_stories`."""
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
        """Edit this story; see :meth:`Client.edit_story`."""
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
        """Replace this story's caption (an empty one removes it)."""
        return await self.edit(
            caption=caption, parse_mode=parse_mode, caption_entities=caption_entities
        )

    async def react(self, reaction: str | int | None = None) -> bool:
        """React to this story; see :meth:`Client.send_story_reaction`."""
        client, chat_id = self._bound()
        return await client.send_story_reaction(chat_id, self.id, reaction)

    async def pin(self) -> bool:
        """Keep this story on the profile after it expires."""
        client, chat_id = self._bound()
        return bool(await client.pin_stories(chat_id, self.id))

    async def unpin(self) -> bool:
        """Stop keeping this story on the profile."""
        client, chat_id = self._bound()
        return bool(await client.unpin_stories(chat_id, self.id))

    async def export_link(self) -> str:
        """This story's t.me link; see :meth:`Client.export_story_link`."""
        client, chat_id = self._bound()
        return await client.export_story_link(chat_id, self.id)

    async def forward(self, chat_id: int | str, **kwargs: Any) -> Any:
        """Share this story in a chat; see :meth:`Client.forward_story`."""
        client, from_chat_id = self._bound()
        return await client.forward_story(chat_id, from_chat_id, self.id, **kwargs)

    async def read(self) -> bool:
        """Mark the chat's stories up to this one as seen."""
        client, chat_id = self._bound()
        return bool(await client.read_stories(chat_id, self.id))

    async def download(self, file_name: str = "downloads/", **kwargs: Any) -> Any:
        """Download this story's photo or video; see :meth:`Client.download_media`."""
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
    """One entry of a story's viewer or reactor list.

    ``type`` says which: ``"view"`` (``user`` saw it at ``date``, maybe
    with a ``reaction``), ``"reaction"`` (``user`` or ``chat`` reacted),
    ``"forward"`` (``message`` forwarded the story to a public chat) or
    ``"repost"`` (``story`` reposted it). ``is_blocked`` and
    ``is_blocked_from_stories`` tell whether the account blocked the viewer
    entirely or from its stories.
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
    """A reason to pick when reporting: show ``text``, send back ``option``."""

    def __init__(self, *, text: str, option: bytes) -> None:
        self.text = text
        self.option = option


class ReportResult(Object):
    """Telegram's answer to a report.

    ``type`` is ``"choose_option"`` (report again with one of ``options``),
    ``"add_comment"`` (report again with ``option`` and a comment, which
    ``is_optional`` may allow to be empty) or ``"reported"`` (done).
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
    """The stories one chat has up (``Client.get_all_stories``), and up to
    which one the account has seen them (``max_read_id``)."""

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
    """Stealth mode (Premium): on until ``active_until_date``; it cannot be
    turned on again before ``cooldown_until_date``."""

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
    """A named album of a chat's profile stories, with a photo or video
    cover."""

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
    """The account saw a chat's stories up to ``max_id`` (on any of its
    devices)."""

    def __init__(self, *, chat: Chat | None, max_id: int, client: Client | None = None) -> None:
        self._client = client
        self.chat = chat
        self.max_id = max_id

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StoriesRead:
        return cls(chat=_chat(client, data.get("chat")), max_id=data["max_id"], client=client)


class StoryReactionUpdated(Update):
    """A reaction to a story.

    With ``is_outgoing``, the account reacted (on another device) to story
    ``story_id`` of ``chat``; otherwise ``user`` (or ``actor_chat``) reacted
    to one of the account's own stories, and ``chat`` is None.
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
