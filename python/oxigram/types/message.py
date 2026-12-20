from __future__ import annotations

import contextlib
import json
import logging
from datetime import datetime
from io import BytesIO
from typing import TYPE_CHECKING, Any

from .._compat import PYROGRAM_MEDIA_TYPES, PYROGRAM_SERVICE_TYPES, is_legacy, legacy_entities
from ..enums import ChatType, MessageMediaType, MessageServiceType, ParseMode, PollType
from ..errors import MessageIdsEmpty
from ..utils import datetime_to_timestamp, get_channel_id, timestamp_to_datetime
from .chat import Chat
from .contact import Contact
from .dice import Dice
from .formatted import Str
from .forum_topic import (
    TOPIC_SERVICE_TYPES,
    ForumTopicClosed,
    ForumTopicCreated,
    ForumTopicEdited,
    ForumTopicReopened,
    GeneralForumTopicHidden,
    GeneralForumTopicUnhidden,
)
from .game import Game
from .inline_keyboard import InlineKeyboardMarkup
from .link_preview import LinkPreviewOptions
from .location import Location
from .media import MEDIA_KIND_TYPES
from .message_entity import MessageEntity
from .object import pyrogram_dump
from .photo import Photo
from .poll import Poll
from .reply import ReplyParameters, TextQuote
from .reply_keyboard import ReplyKeyboardMarkup, ReplyMarkup, reply_markup_from_dict
from .service import (
    ChatShared,
    MessageReactions,
    UsersShared,
    VideoChatEnded,
    VideoChatMembersInvited,
    VideoChatScheduled,
    VideoChatStarted,
    WebAppData,
    video_chat_scheduled,
)
from .story import Story
from .update import Update
from .user import User
from .venue import Venue
from .web_page import WebPage

if TYPE_CHECKING:
    from collections.abc import Callable

    from ..client import Client

log = logging.getLogger(__name__)


def _obj_json(obj: Any) -> Any:
    """Best-effort dict form for nested objects (``json()`` or the raw value)."""
    if obj is None or isinstance(obj, (str, int, float, bool, list)):
        return obj
    json_method = getattr(obj, "json", None)
    if callable(json_method):
        return json_method()
    return str(obj)


class Message(Update):
    """A message (Pyrogram-compatible subset), built from the native schema
    dict; bound methods go through the owning client."""

    def __init__(self, **kwargs: Any) -> None:
        # Every Pyrogram-visible field defaults to None so `if message.photo:`
        # style checks work on fields oxigram does not fill.
        self._client: Client | None = None
        self.id: int | None = None
        self.text: str | None = None
        self.caption: str | None = None
        self.date: datetime | None = None
        self.outgoing: bool = False
        self.service: MessageServiceType | None = None
        self.empty: bool = False
        self.chat: Chat | None = None
        self.from_user: User | None = None
        self.sender_chat: Chat | None = None
        self.reply_to_message_id: int | None = None
        self.reply_to_message: Message | None = None
        self.media: Any | None = None
        self.photo: Photo | None = None
        self.video: Any | None = None
        self.audio: Any | None = None
        self.voice: Any | None = None
        self.animation: Any | None = None
        self.document: Any | None = None
        self.sticker: Any | None = None
        self.video_note: Any | None = None
        self.poll: Poll | None = None
        self.location: Location | None = None
        self.venue: Venue | None = None
        self.contact: Contact | None = None
        self.dice: Dice | None = None
        self.game: Game | None = None
        self.web_page: WebPage | None = None
        self.reply_markup: ReplyMarkup | None = None
        self.entities: Any | None = None
        self.caption_entities: Any | None = None
        self.has_media_spoiler: bool | None = None
        self.mentioned: bool | None = None
        self.via_bot: User | None = None
        self.forward_date: datetime | None = None
        self.forward_from: User | None = None
        self.forward_sender_name: str | None = None
        self.forward_from_chat: Chat | None = None
        self.forward_from_message_id: int | None = None
        self.forward_signature: str | None = None
        self.edit_date: datetime | None = None
        self.views: int | None = None
        self.forwards: int | None = None
        self.author_signature: str | None = None
        self.has_protected_content: bool | None = None
        self.new_chat_members: list[User] | None = None
        self.left_chat_member: User | None = None
        self.new_chat_title: str | None = None
        self.new_chat_photo: Photo | None = None
        self.delete_chat_photo: bool | None = None
        self.group_chat_created: bool | None = None
        self.supergroup_chat_created: bool | None = None
        self.channel_chat_created: bool | None = None
        self.migrate_to_chat_id: int | None = None
        self.migrate_from_chat_id: int | None = None
        self.pinned_message: Message | None = None
        self._pinned_message_id: int | None = None
        self.game_high_score: int | None = None
        self.video_chat_started: VideoChatStarted | None = None
        self.video_chat_ended: VideoChatEnded | None = None
        self.video_chat_scheduled: VideoChatScheduled | None = None
        self.video_chat_members_invited: VideoChatMembersInvited | None = None
        self.web_app_data: WebAppData | None = None
        self.reactions: MessageReactions | None = None
        self.reply_to_top_message_id: int | None = None
        # Past Pyrogram 2.0.106 (see `_compat`): forum topics.
        self.message_thread_id: int | None = None
        self.is_topic_message: bool | None = None
        self.quote: TextQuote | None = None
        self.story: Story | None = None
        self.effect_id: int | None = None
        self.show_caption_above_media: bool | None = None
        self.link_preview_options: LinkPreviewOptions | None = None
        self.forum_topic_created: ForumTopicCreated | None = None
        self.forum_topic_edited: ForumTopicEdited | None = None
        self.forum_topic_closed: ForumTopicClosed | None = None
        self.forum_topic_reopened: ForumTopicReopened | None = None
        self.general_forum_topic_hidden: GeneralForumTopicHidden | None = None
        self.general_forum_topic_unhidden: GeneralForumTopicUnhidden | None = None
        self.users_shared: UsersShared | None = None
        self.chat_shared: ChatShared | None = None
        self.media_group_id: str | None = None
        self.scheduled: bool | None = None
        self.from_scheduled: bool | None = None
        self.command: Any | None = None
        self.matches: Any | None = None
        self.__dict__.update(kwargs)

    # -- construction ---------------------------------------------------------

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> Message:
        self = cls()
        self._client = client
        self.id = data.get("id")
        self.text = data.get("text")
        self.caption = data.get("caption")
        self.date = timestamp_to_datetime(data.get("date"))
        self.outgoing = bool(data.get("outgoing"))
        self.service = MessageServiceType(data["service"]) if data.get("service") else None
        if is_legacy(client) and self.service not in PYROGRAM_SERVICE_TYPES:
            # a kind Pyrogram did not know leaves `service` unset there
            self.service = None
        self.empty = bool(data.get("empty"))
        self.chat = Chat._from_dict(data.get("chat"))
        if self.chat is not None and client is not None:
            self.chat._bind(client)
        self.from_user = User._parse(client, data.get("from_user"))
        self.sender_chat = Chat._from_dict(data.get("sender_chat"))
        if self.sender_chat is not None and client is not None:
            self.sender_chat._bind(client)
        self.reply_to_message_id = data.get("reply_to_message_id")
        self.mentioned = data.get("mentioned")
        self.from_scheduled = data.get("from_scheduled")
        self.scheduled = bool(data.get("scheduled"))
        self.has_protected_content = data.get("has_protected_content")
        self.media_group_id = data.get("media_group_id")
        self.author_signature = data.get("author_signature")
        self.edit_date = timestamp_to_datetime(data.get("edit_date"))
        self.views = data.get("views")
        self.forwards = data.get("forwards")
        self.via_bot = User._parse(client, data.get("via_bot"))
        self.forward_from = User._parse(client, data.get("forward_from"))
        self.forward_sender_name = data.get("forward_sender_name")
        self.forward_from_chat = Chat._from_dict(data.get("forward_from_chat"))
        self.forward_from_message_id = data.get("forward_from_message_id")
        self.forward_signature = data.get("forward_signature")
        self.forward_date = timestamp_to_datetime(data.get("forward_date"))
        self.new_chat_members = [
            user
            for member in data.get("new_chat_members") or []
            if (user := User._parse(client, member)) is not None
        ] or None
        self.left_chat_member = User._parse(client, data.get("left_chat_member"))
        self.new_chat_title = data.get("new_chat_title")
        self.new_chat_photo = Photo._from_dict(data.get("new_chat_photo"))
        self.delete_chat_photo = data.get("delete_chat_photo")
        self.group_chat_created = data.get("group_chat_created")
        self.channel_chat_created = data.get("channel_chat_created")
        self.migrate_to_chat_id = data.get("migrate_to_chat_id")
        self.migrate_from_chat_id = data.get("migrate_from_chat_id")
        self.game_high_score = data.get("game_high_score")
        self.video_chat_started = (
            VideoChatStarted() if data.get("video_chat_started") is not None else None
        )
        ended = data.get("video_chat_ended")
        self.video_chat_ended = VideoChatEnded(**ended) if ended else None
        self.video_chat_scheduled = video_chat_scheduled(data.get("video_chat_scheduled"))
        invited = data.get("video_chat_members_invited")
        self.video_chat_members_invited = (
            VideoChatMembersInvited(
                users=[
                    user
                    for member in invited.get("users") or []
                    if (user := User._parse(client, member)) is not None
                ]
            )
            if invited
            else None
        )
        web_app_data = data.get("web_app_data")
        self.web_app_data = WebAppData(**web_app_data) if web_app_data else None
        self.reactions = MessageReactions._from_dict(data.get("reactions"))
        self.reply_to_top_message_id = data.get("reply_to_top_message_id")
        self.message_thread_id = data.get("message_thread_id")
        self.is_topic_message = data.get("is_topic_message")
        self.quote = TextQuote._from_dict(data.get("quote"))
        if self.quote is not None:
            self.quote.entities = legacy_entities(client, self.quote.entities)
        self.effect_id = data.get("effect_id")
        self.show_caption_above_media = bool(data.get("show_caption_above_media"))
        self.link_preview_options = LinkPreviewOptions._from_dict(data.get("link_preview_options"))
        for key, service_cls in TOPIC_SERVICE_TYPES.items():
            value = data.get(key)
            setattr(self, key, service_cls(**value) if value is not None else None)
        self._pinned_message_id = data.get("pinned_message_id")
        self.users_shared = UsersShared._from_dict(data.get("users_shared"))
        self.chat_shared = ChatShared._from_dict(data.get("chat_shared"))
        # `media` is a `MessageMediaType`; `True` marks a document the core
        # could not type (an empty document object).
        media = data.get("media") or None
        if isinstance(media, str):
            # an unknown kind stays the raw schema string
            with contextlib.suppress(ValueError):
                media = MessageMediaType(media)
        self.media = media
        story = data.get("story")
        self.story = Story._parse(client, story) if story else None
        self.photo = Photo._from_dict(data.get("photo"))
        # Whichever kind the core classified fills its field; the others stay None.
        for kind, media_cls in MEDIA_KIND_TYPES.items():
            setattr(self, kind, media_cls(**data[kind]) if data.get(kind) else None)
        self.poll = Poll._from_dict(data.get("poll"))
        if self.poll is not None:
            self.poll.explanation_entities = legacy_entities(client, self.poll.explanation_entities)
        self.location = Location._from_dict(data.get("location"))
        self.venue = Venue._from_dict(data.get("venue"))
        self.contact = Contact._from_dict(data.get("contact"))
        self.dice = Dice._from_dict(data.get("dice"))
        self.game = Game._from_dict(data.get("game"))
        self.web_page = WebPage._from_dict(data.get("web_page"))
        self.has_media_spoiler = bool(data.get("has_media_spoiler"))
        # Entities follow the body: caption entities when the core routed
        # the body to `caption`, text entities otherwise.
        entities = legacy_entities(
            client, [MessageEntity(**entity) for entity in data.get("entities") or []]
        )
        if self.caption is not None:
            self.caption_entities = entities
        else:
            self.entities = entities
        if (
            is_legacy(client)
            and self.media not in (None, True)
            and self.media not in PYROGRAM_MEDIA_TYPES
        ):
            # media Pyrogram did not know (`True` is an untyped document,
            # which it did): no media there, and the body is text, as it
            # was without the media
            self.media = None
            if self.caption is not None:
                self.text, self.caption = self.caption, None
                self.entities, self.caption_entities = self.caption_entities, None
        # Str remembers the entities, for `text.html` / `text.markdown`
        if self.text:
            self.text = Str(self.text).init(entities or [])
        if self.caption:
            self.caption = Str(self.caption).init(entities or [])
        self.reply_markup = reply_markup_from_dict(data.get("reply_markup"))
        self.command = None
        self.matches = None
        return self

    @classmethod
    async def _parse(cls, client: Client | None, data: dict[str, Any], replies: int = 1) -> Message:
        """Build a Message from a schema dict, resolving its reply header.

        Mirrors Pyrogram's `Message._parse`: the replied-to message comes
        from the client's message cache, else is fetched by passing the
        *replying* message's own id (the ``InputMessageReplyTo`` lookup).
        The reply is never expanded further, and a reply that vanished
        (``MESSAGE_IDS_EMPTY``) is left unset. ``replies=0`` skips the fetch
        (the batch form `get_messages` uses) but still caches the message;
        service and empty messages are neither expanded nor cached.
        """
        self = cls._from_dict(client, data)
        if self.sticker is not None and client is not None:
            await self.sticker._resolve_set_name(client)
        if self.service is MessageServiceType.PINNED_MESSAGE and replies > 0:
            # the pinned message is the one this service message replies to
            self.pinned_message = await self._fetch_replied(client)
        if self.empty or self.service:
            return self
        if (
            replies > 0
            and client is not None
            and self.reply_to_message_id is not None
            and self.reply_to_message is None
            and self.chat is not None
            and self.chat.id is not None
            and self.id is not None
        ):
            self.reply_to_message = await self._fetch_replied(client)
        # Poll messages are not cached: re-fetching keeps their votes fresh.
        if (
            client is not None
            and self.chat is not None
            and self.chat.id is not None
            and self.id is not None
            and not self.poll
        ):
            client.message_cache[(self.chat.id, self.id)] = self
        return self

    async def _fetch_replied(self, client: Client | None) -> Message | None:
        """The message this one replies to: from the client's message cache,
        else fetched (a vanished one is ``None``)."""
        reply_id = self.reply_to_message_id or self._pinned_message_id
        if client is None or reply_id is None or self.id is None:
            return None
        if self.chat is None or self.chat.id is None:
            return None
        cached = client.message_cache[(self.chat.id, reply_id)]
        if cached is not None:
            return cached
        with contextlib.suppress(MessageIdsEmpty):
            return await client.get_messages(self.chat.id, reply_to_message_ids=self.id, replies=0)
        return None

    # -- properties -----------------------------------------------------------

    @property
    def incoming(self) -> bool:
        return not self.outgoing

    @property
    def client(self) -> Client:
        """The client this message is bound to (set by the dispatcher)."""
        if self._client is None:
            raise ConnectionError(
                "this Message is not bound to a client; it was likely built "
                "manually instead of received"
            )
        return self._client

    # -- bound methods --------------------------------------------------------

    def _bound_chat_id(self) -> int:
        if self.chat is None or self.chat.id is None:
            raise ValueError("this message has no chat; it cannot be replied to or edited")
        return self.chat.id

    def _bound_message_id(self) -> int:
        if self.id is None:
            raise ValueError("this message has no id; it cannot be edited or deleted")
        return self.id

    def _reply_args(self, quote: bool | None, reply_to_message_id: int | None) -> dict[str, Any]:
        """Target chat and reply id for a ``reply_*`` call, applying the quote rule."""
        if reply_to_message_id is None:
            if quote is None:
                quote = self.chat is not None and self.chat.type != ChatType.PRIVATE
            if quote:
                reply_to_message_id = self.id
        args: dict[str, Any] = {
            "chat_id": self._bound_chat_id(),
            "reply_to_message_id": reply_to_message_id,
        }
        # Past Pyrogram 2.0.106, whose replies to a topic message without
        # quoting it land in the General topic: the reply stays in the topic.
        if self.is_topic_message and self.message_thread_id and not is_legacy(self._client):
            args["message_thread_id"] = self.message_thread_id
        return args

    async def reply_text(
        self,
        text: str,
        quote: bool | None = None,
        parse_mode: ParseMode | None = None,
        entities: list[MessageEntity] | None = None,
        disable_web_page_preview: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: datetime | None = None,
        protect_content: bool | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with text; see :meth:`Client.send_message` (``kwargs`` are
        its keyword-only options)."""
        return await self.client.send_message(
            **self._reply_args(quote, reply_to_message_id),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
            reply_markup=reply_markup,
            **kwargs,
        )

    reply = reply_text

    async def reply_photo(
        self,
        photo: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a photo; see :meth:`Client.send_photo`."""
        return await self.client.send_photo(
            **self._reply_args(quote, reply_to_message_id),
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            ttl_seconds=ttl_seconds,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_document(
        self,
        document: Any,
        quote: bool | None = None,
        thumb: Any | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        file_name: str | None = None,
        force_document: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: datetime | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a document; see :meth:`Client.send_document`."""
        return await self.client.send_document(
            **self._reply_args(quote, reply_to_message_id),
            document=document,
            thumb=thumb,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            file_name=file_name,
            force_document=force_document,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_video(
        self,
        video: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any | None = None,
        supports_streaming: bool = True,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a video; see :meth:`Client.send_video`."""
        return await self.client.send_video(
            **self._reply_args(quote, reply_to_message_id),
            video=video,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            ttl_seconds=ttl_seconds,
            duration=duration,
            width=width,
            height=height,
            thumb=thumb,
            supports_streaming=supports_streaming,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_audio(
        self,
        audio: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        duration: int = 0,
        performer: str | None = None,
        title: str | None = None,
        thumb: Any | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with an audio file; see :meth:`Client.send_audio`."""
        return await self.client.send_audio(
            **self._reply_args(quote, reply_to_message_id),
            audio=audio,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            performer=performer,
            title=title,
            thumb=thumb,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_voice(
        self,
        voice: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        duration: int = 0,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a voice note; see :meth:`Client.send_voice`."""
        return await self.client.send_voice(
            **self._reply_args(quote, reply_to_message_id),
            voice=voice,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_animation(
        self,
        animation: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any | None = None,
        disable_notification: bool | None = None,
        reply_markup: ReplyMarkup | None = None,
        reply_to_message_id: int | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with an animation; see :meth:`Client.send_animation`."""
        return await self.client.send_animation(
            **self._reply_args(quote, reply_to_message_id),
            animation=animation,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            duration=duration,
            width=width,
            height=height,
            thumb=thumb,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_poll(
        self,
        question: str,
        options: list[str],
        is_anonymous: bool = True,
        type: Any = PollType.REGULAR,
        allows_multiple_answers: bool | None = None,
        correct_option_id: int | None = None,
        explanation: str | None = None,
        explanation_parse_mode: ParseMode | None = None,
        explanation_entities: list[MessageEntity] | None = None,
        open_period: int | None = None,
        close_date: datetime | None = None,
        is_closed: bool | None = None,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: datetime | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with a poll; see :meth:`Client.send_poll` (``kwargs`` are
        its keyword-only options)."""
        return await self.client.send_poll(
            **self._reply_args(quote, reply_to_message_id),
            question=question,
            options=options,
            is_anonymous=is_anonymous,
            type=type,
            allows_multiple_answers=allows_multiple_answers,
            correct_option_id=correct_option_id,
            explanation=explanation,
            explanation_parse_mode=explanation_parse_mode,
            explanation_entities=explanation_entities,
            open_period=open_period,
            close_date=close_date,
            is_closed=is_closed,
            disable_notification=disable_notification,
            protect_content=protect_content,
            schedule_date=schedule_date,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_sticker(
        self,
        sticker: Any,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a sticker; see :meth:`Client.send_sticker`."""
        return await self.client.send_sticker(
            **self._reply_args(quote, reply_to_message_id),
            sticker=sticker,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_video_note(
        self,
        video_note: Any,
        quote: bool | None = None,
        duration: int = 0,
        length: int = 1,
        thumb: Any | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        progress: Callable[..., Any] | None = None,
        progress_args: tuple = (),
        **kwargs: Any,
    ) -> Message | None:
        """Reply with a video note; see :meth:`Client.send_video_note`."""
        return await self.client.send_video_note(
            **self._reply_args(quote, reply_to_message_id),
            video_note=video_note,
            duration=duration,
            length=length,
            thumb=thumb,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
            **kwargs,
        )

    async def reply_location(
        self,
        latitude: float,
        longitude: float,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with a location; see :meth:`Client.send_location`."""
        return await self.client.send_location(
            **self._reply_args(quote, reply_to_message_id),
            latitude=latitude,
            longitude=longitude,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_venue(
        self,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        quote: bool | None = None,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with a venue; see :meth:`Client.send_venue`."""
        return await self.client.send_venue(
            **self._reply_args(quote, reply_to_message_id),
            latitude=latitude,
            longitude=longitude,
            title=title,
            address=address,
            foursquare_id=foursquare_id,
            foursquare_type=foursquare_type,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_contact(
        self,
        phone_number: str,
        first_name: str,
        quote: bool | None = None,
        last_name: str | None = None,
        vcard: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with a phone contact; see :meth:`Client.send_contact`."""
        return await self.client.send_contact(
            **self._reply_args(quote, reply_to_message_id),
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name,
            vcard=vcard,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_media_group(
        self,
        media: list[Any],
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        **kwargs: Any,
    ) -> list[Message]:
        """Reply with an album; see :meth:`Client.send_media_group`."""
        return await self.client.send_media_group(
            **self._reply_args(quote, reply_to_message_id),
            media=media,
            disable_notification=disable_notification,
            **kwargs,
        )

    async def reply_cached_media(
        self,
        file_id: str,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with media already on Telegram; see :meth:`Client.send_cached_media`."""
        return await self.client.send_cached_media(
            **self._reply_args(quote, reply_to_message_id),
            file_id=file_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_chat_action(self, action: Any) -> bool:
        """Send a chat action to this message's chat; see :meth:`Client.send_chat_action`."""
        return await self.client.send_chat_action(chat_id=self._bound_chat_id(), action=action)

    async def reply_game(
        self,
        game_short_name: str,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply with a game; see :meth:`Client.send_game`."""
        return await self.client.send_game(
            **self._reply_args(quote, reply_to_message_id),
            game_short_name=game_short_name,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def download(
        self,
        file_name: str = "",
        in_memory: bool = False,
        block: bool = True,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> str | BytesIO | None:
        """Download this message's media (see :meth:`Client.download_media`)."""
        return await self.client.download_media(
            message=self,
            file_name=file_name,
            in_memory=in_memory,
            block=block,
            progress=progress,
            progress_args=progress_args,
        )

    async def edit_text(
        self,
        text: str,
        parse_mode: ParseMode | None = None,
        entities: list[MessageEntity] | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: ReplyMarkup | None = None,
        *,
        link_preview_options: LinkPreviewOptions | None = None,
    ) -> Message:
        """Edit this message's text. (Alias: ``edit``.)

        Returns the edited Message.
        """
        return await self.client.edit_message_text(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            reply_markup=reply_markup,
            link_preview_options=link_preview_options,
        )

    edit = edit_text

    async def edit_caption(
        self,
        caption: str,
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: ReplyMarkup | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> Message:
        """Edit this media message's caption.

        Returns the edited Message.
        """
        return await self.client.edit_message_caption(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            reply_markup=reply_markup,
            show_caption_above_media=show_caption_above_media,
        )

    async def edit_media(self, media: Any, reply_markup: ReplyMarkup | None = None) -> Message:
        """Replace this message's media (an :class:`~oxigram.types.InputMedia`
        descriptor).

        Returns the edited Message.
        """
        return await self.client.edit_message_media(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            media=media,
            reply_markup=reply_markup,
        )

    async def edit_reply_markup(self, reply_markup: ReplyMarkup | None = None) -> Message:
        """Edit only this message's inline keyboard.

        Returns the edited Message.
        """
        return await self.client.edit_message_reply_markup(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            reply_markup=reply_markup,
        )

    async def pin(
        self, disable_notification: bool = False, both_sides: bool = False
    ) -> Message | None:
        """Pin this message (see :meth:`Client.pin_chat_message`)."""
        return await self.client.pin_chat_message(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            disable_notification=disable_notification,
            both_sides=both_sides,
        )

    async def unpin(self) -> bool:
        """Unpin this message."""
        return await self.client.unpin_chat_message(
            chat_id=self._bound_chat_id(), message_id=self._bound_message_id()
        )

    async def delete(self, revoke: bool = True) -> int:
        return await self.client.delete_messages(
            chat_id=self._bound_chat_id(),
            message_ids=self._bound_message_id(),
            revoke=revoke,
        )

    async def forward(
        self,
        chat_id: int | str,
        disable_notification: bool | None = None,
        schedule_date: datetime | None = None,
    ) -> Message:
        """Forward this message to ``chat_id``."""
        return await self.client.forward_messages(
            chat_id=chat_id,
            from_chat_id=self._bound_chat_id(),
            message_ids=self._bound_message_id(),
            disable_notification=disable_notification,
            schedule_date=schedule_date,
        )

    async def copy(
        self,
        chat_id: int | str,
        caption: str | None = None,
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: datetime | None = None,
        protect_content: bool | None = None,
        reply_markup: Any = object,
        *,
        message_thread_id: int | None = None,
        reply_parameters: ReplyParameters | None = None,
    ) -> Message | None:
        """Send a copy of this message to ``chat_id``: the same text or
        media, without the forward header. ``caption`` replaces a media
        caption (``None`` keeps it); ``reply_markup`` replaces the keyboard
        (left out, the original one is kept).

        Service, empty and (for user accounts) game messages are not copied:
        a warning is logged and ``None`` returned, as in Pyrogram.

        Raises:
            ValueError: the message holds media that cannot be copied.
        """
        client = self.client
        markup = self.reply_markup if reply_markup is object else reply_markup
        common: dict[str, Any] = {
            "disable_notification": disable_notification,
            "schedule_date": schedule_date,
        }
        # past Pyrogram 2.0.106: only passed when given
        if message_thread_id is not None:
            common["message_thread_id"] = message_thread_id
        if reply_parameters is not None:
            common["reply_parameters"] = reply_parameters
        sent: dict[str, Any] = {
            **common,
            "reply_to_message_id": reply_to_message_id,
            "protect_content": protect_content,
            "reply_markup": markup,
        }
        if self.service:
            log.warning(
                "Service messages cannot be copied. chat_id: %s, message_id: %s",
                self.chat.id if self.chat else None,
                self.id,
            )
            return None
        if self.game and not (client.me and client.me.is_bot):
            log.warning(
                "Users cannot send messages with Game media type. chat_id: %s, message_id: %s",
                self.chat.id if self.chat else None,
                self.id,
            )
            return None
        if self.empty:
            log.warning("Empty messages cannot be copied.")
            return None
        if self.text:
            return await client.send_message(
                chat_id,
                text=self.text,
                entities=self.entities,
                parse_mode=ParseMode.DISABLED,
                disable_web_page_preview=not self.web_page,
                **sent,
            )
        if not self.media:
            raise ValueError("Can't copy this message")

        for kind in ("photo", "audio", "document", "video", "animation", "voice"):
            item = getattr(self, kind)
            if item is not None:
                if caption is None:
                    caption, parse_mode = self.caption or "", ParseMode.DISABLED
                    caption_entities = self.caption_entities
                return await client.send_cached_media(
                    chat_id,
                    item.file_id,
                    caption=caption,
                    parse_mode=parse_mode,
                    caption_entities=caption_entities,
                    **sent,
                )
        for kind in ("sticker", "video_note"):
            item = getattr(self, kind)
            if item is not None:
                return await client.send_cached_media(chat_id, item.file_id, **sent)
        if self.contact:
            contact = self.contact
            return await client.send_contact(
                chat_id,
                phone_number=contact.phone_number or "",
                first_name=contact.first_name or "",
                last_name=contact.last_name,
                vcard=contact.vcard,
                **common,
            )
        if self.venue and self.venue.location:
            venue, where = self.venue, self.venue.location
            return await client.send_venue(
                chat_id,
                latitude=where.latitude or 0.0,
                longitude=where.longitude or 0.0,
                title=venue.title or "",
                address=venue.address or "",
                foursquare_id=venue.foursquare_id,
                foursquare_type=venue.foursquare_type,
                **common,
            )
        if self.location:
            return await client.send_location(
                chat_id,
                latitude=self.location.latitude or 0.0,
                longitude=self.location.longitude or 0.0,
                **common,
            )
        if self.poll:
            return await client.send_poll(
                chat_id,
                question=self.poll.question or "",
                options=[option.text or "" for option in self.poll.options or []],
                **common,
            )
        if self.game:
            return await client.send_game(
                chat_id,
                game_short_name=self.game.short_name or "",
                disable_notification=disable_notification,
            )
        raise ValueError("Unknown media type")

    async def click(
        self,
        x: int | str = 0,
        y: int | None = None,
        quote: bool | None = None,
        timeout: int = 10,
    ) -> Any:
        """Press a button of this message's keyboard, as a user would.

        ``x`` alone picks the ``x``-th button counting row by row, or the
        button labeled ``x``; ``x`` and ``y`` pick column ``x`` of row
        ``y``. A reply-keyboard button sends its text as a reply; an inline
        one answers with the bot's callback answer for a callback button
        (see :meth:`Client.request_callback_answer`), else the button's URL
        or switch-inline query.

        Raises:
            ValueError: there is no keyboard, or no such button.
        """
        markup = self.reply_markup
        if isinstance(markup, ReplyKeyboardMarkup):
            rows: list[list[Any]] = markup.keyboard
        elif isinstance(markup, InlineKeyboardMarkup):
            rows = markup.inline_keyboard
        else:
            raise ValueError("The message doesn't contain any keyboard")

        def label(button: Any) -> str:
            return button if isinstance(button, str) else button.text

        if isinstance(x, int) and y is None:
            buttons = [button for row in rows for button in row]
            if not -len(buttons) <= x < len(buttons):
                raise ValueError(f"The button at index {x} doesn't exist")
            button = buttons[x]
        elif isinstance(x, int) and isinstance(y, int):
            try:
                button = rows[y][x]
            except IndexError:
                raise ValueError(f"The button at position ({x}, {y}) doesn't exist") from None
        elif isinstance(x, str) and y is None:
            button = next((button for row in rows for button in row if label(button) == x), None)
            if button is None:
                raise ValueError(f"The button with label '{x}' doesn't exists")
        else:
            raise ValueError("Invalid arguments")

        if isinstance(markup, ReplyKeyboardMarkup):
            return await self.reply(label(button), quote=quote)
        if button.callback_data:
            return await self.client.request_callback_answer(
                chat_id=self._bound_chat_id(),
                message_id=self._bound_message_id(),
                callback_data=button.callback_data,
                timeout=timeout,
            )
        for target in (
            button.url,
            button.switch_inline_query,
            button.switch_inline_query_current_chat,
        ):
            if target:
                return target
        raise ValueError("This button is not supported yet")

    async def reply_inline_bot_result(
        self,
        query_id: int,
        result_id: str,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
    ) -> Any:
        """Reply with a result of :meth:`Client.get_inline_bot_results`."""
        return await self.client.send_inline_bot_result(
            disable_notification=disable_notification,
            query_id=query_id,
            result_id=result_id,
            **self._reply_args(quote, reply_to_message_id),
        )

    async def get_media_group(self) -> list[Message]:
        """The messages of the album this message belongs to."""
        return await self.client.get_media_group(self._bound_chat_id(), self._bound_message_id())

    async def vote(self, option: int) -> Poll:
        """Vote for an option (0-based) of this message's poll."""
        return await self.client.vote_poll(self._bound_chat_id(), self._bound_message_id(), option)

    async def retract_vote(self) -> Poll:
        """Take back the vote in this message's poll."""
        return await self.client.retract_vote(self._bound_chat_id(), self._bound_message_id())

    async def react(
        self,
        emoji: int | str | list[int | str] | None = "",
        big: bool = False,
        *,
        add_to_recent: bool = False,
    ) -> bool:
        """React to this message (an empty ``emoji`` removes the reaction);
        see :meth:`Client.send_reaction`."""
        return await self.client.send_reaction(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            emoji=emoji,
            big=big,
            add_to_recent=add_to_recent,
        )

    @property
    def link(self) -> str:
        """The t.me link of this message: by username for public groups and
        channels, else the ``t.me/c/`` form."""
        chat = self.chat
        if (
            chat is not None
            and chat.username
            and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL)
        ):
            return f"https://t.me/{chat.username}/{self.id}"
        return f"https://t.me/c/{get_channel_id(self._bound_chat_id())}/{self.id}"

    # -- serialization ----------------------------------------------------------

    def json(self) -> dict[str, Any]:
        """This message as a Bot API-style dict (``message_id``, ``from``); an
        oxigram helper. ``str(message)`` gives Pyrogram's own dump."""
        out: dict[str, Any] = {
            "message_id": self.id,
            "chat": _obj_json(self.chat),
            "from": _obj_json(self.from_user),
            "text": self.text,
            "caption": self.caption,
            "date": datetime_to_timestamp(self.date),
            "outgoing": self.outgoing,
            "service": self.service,
            "reply_to_message_id": self.reply_to_message_id,
        }
        if self.empty:
            out["empty"] = True
        if self.reply_to_message is not None:
            out["reply_to_message"] = _obj_json(self.reply_to_message)
        if self.sender_chat is not None:
            out["sender_chat"] = _obj_json(self.sender_chat)
        if self.media is not None:
            out["media"] = self.media
        for kind in (
            "photo",
            "video",
            "audio",
            "voice",
            "animation",
            "document",
            "sticker",
            "video_note",
            "poll",
            "location",
            "venue",
            "contact",
            "dice",
            "game",
        ):
            value = getattr(self, kind)
            if value is not None:
                out[kind] = _obj_json(value)
        if self.has_media_spoiler:
            out["has_media_spoiler"] = True
        entities = self.caption_entities if self.media else self.entities
        if entities:
            out["entities"] = [entity.json() for entity in entities]
        if self.reply_markup is not None:
            out["reply_markup"] = self.reply_markup
        return out

    def __str__(self) -> str:
        return json.dumps(pyrogram_dump(self), indent=4, ensure_ascii=False)

    # -- misc -------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Message)
            and self.chat is not None
            and other.chat is not None
            and self.chat.id == other.chat.id
            and self.id == other.id
        )

    def __hash__(self) -> int:
        return hash((self.chat.id if self.chat else None, self.id))

    def __repr__(self) -> str:
        return f"Message(id={self.id!r}, chat={self.chat!r}, text={self.text!r})"
