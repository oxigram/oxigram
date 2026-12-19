from __future__ import annotations

import contextlib
import json
from datetime import datetime
from io import BytesIO
from typing import TYPE_CHECKING, Any

from ..enums import ChatType, MessageMediaType
from ..errors import ContinuePropagation, MessageIdsEmpty, StopPropagation
from .chat import Chat
from .contact import Contact
from .dice import Dice
from .game import Game
from .inline_keyboard import InlineKeyboardMarkup
from .location import Location
from .media import MEDIA_KIND_TYPES
from .message_entity import MessageEntity
from .photo import Photo
from .poll import Poll
from .update import Update
from .user import User
from .venue import Venue
from .web_page import WebPage

if TYPE_CHECKING:
    from ..client import Client


def _obj_json(obj: Any) -> Any:
    """Best-effort dict form for nested objects (``json()`` or the raw value)."""
    if obj is None or isinstance(obj, (str, int, float, bool, list)):
        return obj
    json_method = getattr(obj, "json", None)
    if callable(json_method):
        return json_method()
    return str(obj)


class Message(Update):
    """A message (Pyrogram-compatible subset).

    Instances are built from the native schema dicts; bound methods hold a
    reference to the owning client, exactly like Pyrogram does.
    """

    def __init__(self, **kwargs: Any) -> None:
        # Every Pyrogram-visible field defaults to None so bots can do
        # `if message.photo:` style checks on data that isn't parsed yet.
        self._client: Client | None = None
        self.id: int | None = None
        self.text: str | None = None
        self.caption: str | None = None
        self.date: datetime | None = None
        self.outgoing: bool = False
        self.service: bool = False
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
        self.reply_markup: Any | None = None
        self.entities: Any | None = None
        self.caption_entities: Any | None = None
        self.has_media_spoiler: bool | None = None
        self.mentioned: bool | None = None
        self.via_bot: User | None = None
        self.forward_date: int | None = None
        self.forward_from: User | None = None
        self.forward_from_chat: Chat | None = None
        self.new_chat_members: Any | None = None
        self.left_chat_member: User | None = None
        self.new_chat_title: str | None = None
        self.new_chat_photo: Any | None = None
        self.delete_chat_photo: bool | None = None
        self.group_chat_created: bool | None = None
        self.supergroup_chat_created: bool | None = None
        self.channel_chat_created: bool | None = None
        self.migrate_to_chat_id: int | None = None
        self.migrate_from_chat_id: int | None = None
        self.pinned_message: Message | None = None
        self.game_high_score: int | None = None
        self.video_chat_started: bool | None = None
        self.video_chat_ended: bool | None = None
        self.video_chat_members_invited: Any | None = None
        self.media_group_id: int | None = None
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
        self.date = datetime.fromtimestamp(data["date"]) if data.get("date") else None
        self.outgoing = bool(data.get("outgoing"))
        self.service = bool(data.get("service"))
        self.empty = bool(data.get("empty"))
        self.chat = Chat._from_dict(data.get("chat"))
        if self.chat is not None and client is not None:
            self.chat._bind(client)
        self.from_user = User._from_dict(data.get("from_user"))
        self.sender_chat = Chat._from_dict(data.get("sender_chat"))
        self.reply_to_message_id = data.get("reply_to_message_id")
        # `media` is a `MessageMediaType`; `True` marks a document the core
        # could not type (an empty document object).
        media = data.get("media") or None
        if isinstance(media, str):
            # an unknown kind stays the raw schema string
            with contextlib.suppress(ValueError):
                media = MessageMediaType(media)
        self.media = media
        self.photo = Photo._from_dict(data.get("photo"))
        # The document family: whichever kind the core classified fills its
        # field (the others stay None, like Pyrogram's per-kind attributes).
        for kind, media_cls in MEDIA_KIND_TYPES.items():
            setattr(self, kind, media_cls(**data[kind]) if data.get(kind) else None)
        # Polls are their own media tier, not a document kind.
        self.poll = Poll._from_dict(data.get("poll"))
        # The geo/contact tier: whichever kind the core classified fills its
        # field (the others stay None, like Pyrogram's per-kind attributes).
        self.location = Location._from_dict(data.get("location"))
        self.venue = Venue._from_dict(data.get("venue"))
        self.contact = Contact._from_dict(data.get("contact"))
        self.dice = Dice._from_dict(data.get("dice"))
        self.game = Game._from_dict(data.get("game"))
        self.web_page = WebPage._from_dict(data.get("web_page"))
        self.has_media_spoiler = bool(data.get("has_media_spoiler"))
        # Entities follow the body: caption entities when the core routed
        # the body to `caption`, text entities otherwise.
        entities = [MessageEntity(**entity) for entity in data.get("entities") or []] or None
        if self.caption is not None:
            self.caption_entities = entities
        else:
            self.entities = entities
        # The inline keyboard rides along when the message carries one
        # (the rows dialect the native core echoes edits in).
        self.reply_markup = InlineKeyboardMarkup._from_dict(data.get("reply_markup"))
        self.command = None
        self.matches = None
        return self

    @classmethod
    async def _parse(cls, client: Client | None, data: dict[str, Any], replies: int = 1) -> Message:
        """Build a Message from a schema dict, resolving its reply header.

        This is Pyrogram's `Message._parse` contract: the message a reply
        points at is served from the client's message cache when it was
        seen before, and fetched over the wire otherwise — passing the
        *replying* message's own id, the ``InputMessageReplyTo`` lookup
        Telegram answers with the replied-to message (the Bot API's
        server-side ``reply_to_message``, done client-side like Pyrogram).
        The reply is never expanded further ("it will not contain further
        reply_to_message fields even if it itself is a reply"), and a reply
        that vanished is left unset — Telegram answers
        ``MESSAGE_IDS_EMPTY`` there. ``replies=0`` skips the fetch (the
        batch form `get_messages` parses with) but still caches the
        message; service and empty messages are neither expanded nor
        cached, exactly like Pyrogram.
        """
        self = cls._from_dict(client, data)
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
            cached = client.message_cache[(self.chat.id, self.reply_to_message_id)]
            if cached is not None:
                self.reply_to_message = cached
            else:
                with contextlib.suppress(MessageIdsEmpty):
                    self.reply_to_message = await client.get_messages(
                        self.chat.id, reply_to_message_ids=self.id, replies=0
                    )
        # Every regular parsed message is cached (Pyrogram skips poll
        # messages only — they are stateful and re-fetching keeps the
        # votes fresh) so later replies resolve without a fetch.
        if (
            client is not None
            and self.chat is not None
            and self.chat.id is not None
            and self.id is not None
            and not self.poll
        ):
            client.message_cache[(self.chat.id, self.id)] = self
        return self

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

    @property
    def _chat_id(self) -> int | None:
        return self.chat.id if self.chat else None

    # -- bound methods --------------------------------------------------------

    def _bound_chat_id(self) -> int:
        if self.chat is None or self.chat.id is None:
            raise ValueError("this message has no chat; it cannot be replied to or edited")
        return self.chat.id

    def _bound_message_id(self) -> int:
        if self.id is None:
            raise ValueError("this message has no id; it cannot be edited or deleted")
        return self.id

    async def reply_text(
        self,
        text: str,
        quote: bool | None = None,
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a text message in this message's chat.

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else; ``reply`` is an alias of this method.
        """
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_message(
            chat_id=self._bound_chat_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    reply = reply_text

    def _quote_reply_id(self, quote: bool | None) -> int | None:
        """Pyrogram's quote defaulting: False in private chats, True else."""
        if quote is None:
            quote = self.chat is not None and self.chat.type != ChatType.PRIVATE
        return self.id if quote else None

    async def reply_photo(
        self,
        photo: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a photo in this message's chat.

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else; ``photo`` accepts the same inputs as
        :meth:`Client.send_photo`.
        """
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_photo(
            chat_id=self._bound_chat_id(),
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            ttl_seconds=ttl_seconds,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_document(
        self,
        document: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        force_document: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a document in this message's chat (see :meth:`Client.send_document`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_document(
            chat_id=self._bound_chat_id(),
            document=document,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            force_document=force_document,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_video(
        self,
        video: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a video in this message's chat (see :meth:`Client.send_video`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_video(
            chat_id=self._bound_chat_id(),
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
            file_name=file_name,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_audio(
        self,
        audio: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        duration: int = 0,
        performer: str | None = None,
        title: str | None = None,
        thumb: Any = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send an audio file in this message's chat (see :meth:`Client.send_audio`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_audio(
            chat_id=self._bound_chat_id(),
            audio=audio,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            performer=performer,
            title=title,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_voice(
        self,
        voice: Any,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        duration: int = 0,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a voice note in this message's chat (see :meth:`Client.send_voice`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_voice(
            chat_id=self._bound_chat_id(),
            voice=voice,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_animation(
        self,
        animation: Any,
        quote: bool | None = None,
        caption: str = "",
        unsave: bool = False,
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send an animation in this message's chat (see :meth:`Client.send_animation`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_animation(
            chat_id=self._bound_chat_id(),
            animation=animation,
            caption=caption,
            unsave=unsave,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            duration=duration,
            width=width,
            height=height,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_poll(
        self,
        question: str,
        options: list[str],
        is_anonymous: bool = True,
        type: Any | None = None,
        allows_multiple_answers: bool | None = None,
        correct_option_id: int | None = None,
        explanation: str | None = None,
        explanation_parse_mode: Any | None = None,
        explanation_entities: Any | None = None,
        open_period: int | None = None,
        close_date: Any | None = None,
        is_closed: bool | None = None,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a poll in this message's chat (see :meth:`Client.send_poll`).

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else.
        """
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_poll(
            chat_id=self._bound_chat_id(),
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
            reply_to_message_id=reply_to_message_id,
            schedule_date=schedule_date,
            reply_markup=reply_markup,
        )

    async def reply_sticker(
        self,
        sticker: Any,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a sticker in this message's chat (see
        :meth:`Client.send_sticker`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_sticker(
            chat_id=self._bound_chat_id(),
            sticker=sticker,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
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
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a video note in this message's chat (see
        :meth:`Client.send_video_note`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_video_note(
            chat_id=self._bound_chat_id(),
            video_note=video_note,
            duration=duration,
            length=length,
            thumb=thumb,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_location(
        self,
        latitude: float,
        longitude: float,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a location in this message's chat (see
        :meth:`Client.send_location`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_location(
            chat_id=self._bound_chat_id(),
            latitude=latitude,
            longitude=longitude,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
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
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a venue in this message's chat (see :meth:`Client.send_venue`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_venue(
            chat_id=self._bound_chat_id(),
            latitude=latitude,
            longitude=longitude,
            title=title,
            address=address,
            foursquare_id=foursquare_id,
            foursquare_type=foursquare_type,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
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
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a phone contact in this message's chat (see
        :meth:`Client.send_contact`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_contact(
            chat_id=self._bound_chat_id(),
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name,
            vcard=vcard,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_media_group(
        self,
        media: list[Any],
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
    ) -> list[Message]:
        """Send a media group in this message's chat (see
        :meth:`Client.send_media_group`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_media_group(
            chat_id=self._bound_chat_id(),
            media=media,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
        )

    async def reply_cached_media(
        self,
        file_id: str,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send any media stored on Telegram's servers in this message's
        chat (see :meth:`Client.send_cached_media`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_cached_media(
            chat_id=self._bound_chat_id(),
            file_id=file_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def reply_chat_action(self, action: Any) -> bool:
        """Tell the other party something is happening on our side (see
        :meth:`Client.send_chat_action`)."""
        return await self.client.send_chat_action(
            chat_id=self._bound_chat_id(),
            action=action,
        )

    async def reply_game(
        self,
        game_short_name: str,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a game in this message's chat (see :meth:`Client.send_game`)."""
        if reply_to_message_id is None:
            reply_to_message_id = self._quote_reply_id(quote)

        return await self.client.send_game(
            chat_id=self._bound_chat_id(),
            game_short_name=game_short_name,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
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
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Edit this message's text. (Alias: ``edit``.)

        Returns the edited Message, like Pyrogram.
        """
        return await self.client.edit_message_text(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            reply_markup=reply_markup,
        )

    edit = edit_text

    async def edit_caption(
        self,
        caption: str,
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Edit this media message's caption.

        Returns the edited Message, like Pyrogram.
        """
        return await self.client.edit_message_caption(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            reply_markup=reply_markup,
        )

    async def edit_media(self, media: Any, reply_markup: Any | None = None) -> Message:
        """Replace this message's media (an :class:`~oxigram.types.InputMedia`
        descriptor).

        Returns the edited Message, like Pyrogram.
        """
        return await self.client.edit_message_media(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            media=media,
            reply_markup=reply_markup,
        )

    async def edit_reply_markup(self, reply_markup: Any | None = None) -> Message:
        """Edit only this message's inline keyboard.

        Returns the edited Message, like Pyrogram.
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

    # -- propagation control ----------------------------------------------------

    def stop_propagation(self) -> None:
        raise StopPropagation

    def continue_propagation(self) -> None:
        raise ContinuePropagation

    # -- serialization ----------------------------------------------------------

    def json(self) -> dict[str, Any]:
        """This message as a plain dict (Pyrogram's ``Message.json`` shape)."""
        out: dict[str, Any] = {
            "message_id": self.id,
            "chat": _obj_json(self.chat),
            "from": _obj_json(self.from_user),
            "text": self.text,
            "caption": self.caption,
            "date": int(self.date.timestamp()) if self.date else None,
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
        return json.dumps(self.json(), indent=2, ensure_ascii=False, default=str)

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
