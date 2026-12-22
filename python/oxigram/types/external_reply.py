"""Replies to messages in other chats, past Pyrogram 2.0.106:
`ExternalReplyInfo`, and the media fields it shares with `Message`."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from ..enums import MessageMediaType
from .chat import Chat
from .checklist import Checklist
from .contact import Contact
from .dice import Dice
from .game import Game
from .giveaway import Giveaway, GiveawayWinners
from .live_photo import LivePhoto
from .location import Location
from .media import MEDIA_KIND_TYPES
from .message_origin import MessageOrigin
from .object import Object
from .payments import Invoice, PaidMediaInfo
from .photo import Photo
from .poll import Poll
from .story import Story
from .venue import Venue
from .web_page import WebPage
from .widgets import Widget

if TYPE_CHECKING:
    from ..client import Client
    from .media import Animation, Audio, Document, Sticker, Video, VideoNote, Voice

# The schema keys `media_fields` builds media from.
MEDIA_FIELDS = frozenset(
    {
        "media",
        "story",
        "photo",
        *MEDIA_KIND_TYPES,
        "poll",
        "location",
        "venue",
        "contact",
        "dice",
        "game",
        "web_page",
        "giveaway",
        "giveaway_winners",
        "invoice",
        "paid_media",
        "checklist",
        "live_photo",
        "widget",
    }
)


def media_fields(client: Client | None, data: dict[str, Any]) -> dict[str, Any]:
    """The media attributes of a schema message (or the replied-to message of
    an external reply): ``media``, one object per kind (the one the core
    classified set, the others ``None``) and ``has_media_spoiler``."""
    # `media` is a `MessageMediaType`; `True` marks a document the core
    # could not type (an empty document object).
    media = data.get("media") or None
    if isinstance(media, str):
        # an unknown kind stays the raw schema string
        with contextlib.suppress(ValueError):
            media = MessageMediaType(media)
    story = data.get("story")
    fields: dict[str, Any] = {
        "media": media,
        "story": Story._parse(client, story) if story else None,
        "photo": Photo._from_dict(data.get("photo")),
    }
    for kind, media_cls in MEDIA_KIND_TYPES.items():
        fields[kind] = media_cls(**data[kind]) if data.get(kind) else None
    poll = Poll._from_dict(data.get("poll"))
    if poll is not None:
        poll.explanation_entities = legacy_entities(client, poll.explanation_entities)
        poll.question_entities = legacy_entities(client, poll.question_entities)
        for option in poll.options or []:
            option.text_entities = legacy_entities(client, option.text_entities)
            if option.added_by_user is not None:
                option.added_by_user._client = client
            if option.added_by_chat is not None and client is not None:
                option.added_by_chat._bind(client)
    fields.update(
        poll=poll,
        location=Location._from_dict(data.get("location")),
        venue=Venue._from_dict(data.get("venue")),
        contact=Contact._from_dict(data.get("contact")),
        dice=Dice._from_dict(data.get("dice")),
        game=Game._from_dict(data.get("game")),
        web_page=WebPage._from_dict(data.get("web_page")),
        giveaway=Giveaway._from_dict(client, data.get("giveaway")),
        giveaway_winners=GiveawayWinners._from_dict(client, data.get("giveaway_winners")),
        invoice=Invoice._from_dict(data.get("invoice")),
        paid_media=PaidMediaInfo._from_dict(data.get("paid_media")),
        checklist=Checklist._from_dict(client, data.get("checklist")),
        live_photo=LivePhoto._from_dict(data.get("live_photo")),
        widget=Widget._from_dict(data.get("widget")),
        has_media_spoiler=bool(data.get("has_media_spoiler")),
    )
    return fields


class ExternalReplyInfo(Object):
    """The message a reply answers, when it is in another chat or the reply
    can't reach it in this one (``Message.external_reply``).

    It describes the replied-to message instead of holding it: where it came
    from, and its media, if any. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        origin (MessageOrigin): Who sent the replied-to message, and when.
        chat (Chat): The chat the replied-to message is in, when it is
            another one. ``None`` otherwise.
        message_id (int): The replied-to message's id in ``chat``. ``None``
            without ``chat``.
        media (MessageMediaType): Which kind of media the replied-to message
            holds; the attribute of the same name holds the media itself.
            ``None`` without media.
        photo (Photo): The photo, for a photo message. ``None`` otherwise.
        video (Video): The video, for a video message. ``None`` otherwise.
        audio (Audio): The audio file, for an audio message. ``None``
            otherwise.
        voice (Voice): The voice note, for a voice message. ``None``
            otherwise.
        animation (Animation): The animation, for an animation (GIF) message.
            ``None`` otherwise.
        document (Document): The file, for a message holding a file of no
            more specific kind. ``None`` otherwise.
        sticker (Sticker): The sticker, for a sticker message. ``None``
            otherwise.
        video_note (VideoNote): The round video note, for a video note
            message. ``None`` otherwise.
        poll (Poll): The poll, for a poll message. ``None`` otherwise.
        location (Location): The location, for a location message. ``None``
            otherwise.
        venue (Venue): The venue, for a venue message. ``None`` otherwise.
        contact (Contact): The contact, for a shared contact. ``None``
            otherwise.
        dice (Dice): The dice and the value it rolled. ``None`` otherwise.
        game (Game): The game, for a game message. ``None`` otherwise.
        web_page (WebPage): The link preview, for a text message that shows
            one. ``None`` otherwise.
        story (Story): The story, for a message that shares one. ``None``
            otherwise.
        giveaway (Giveaway): The giveaway, for a message announcing one.
            ``None`` otherwise.
        giveaway_winners (GiveawayWinners): The results of a giveaway with
            public winners. ``None`` otherwise.
        invoice (Invoice): The invoice, for a message asking for a payment.
            ``None`` otherwise.
        paid_media (PaidMediaInfo): The paid media, for a message holding
            media to be paid for in Telegram Stars. ``None`` otherwise.
        checklist (Checklist): The checklist, for a checklist message.
            ``None`` otherwise.
        live_photo (LivePhoto): The live photo, for a live photo message,
            whose still is also in ``photo``. ``None`` otherwise.
        widget (Widget): The HTML widget, for a widget message. ``None``
            otherwise.
        has_media_spoiler (bool): Whether the media is covered by a spoiler
            animation until tapped.

    Example:
        ```python
        @app.on_message()
        async def handler(client, message):
            reply = message.external_reply
            if reply and reply.chat:
                print("replies to", reply.chat.title, reply.message_id)
        ```
    """

    def __init__(
        self,
        *,
        origin: MessageOrigin | None = None,
        chat: Chat | None = None,
        message_id: int | None = None,
        media: MessageMediaType | None = None,
        photo: Photo | None = None,
        video: Video | None = None,
        audio: Audio | None = None,
        voice: Voice | None = None,
        animation: Animation | None = None,
        document: Document | None = None,
        sticker: Sticker | None = None,
        video_note: VideoNote | None = None,
        poll: Poll | None = None,
        location: Location | None = None,
        venue: Venue | None = None,
        contact: Contact | None = None,
        dice: Dice | None = None,
        game: Game | None = None,
        web_page: WebPage | None = None,
        story: Story | None = None,
        giveaway: Giveaway | None = None,
        giveaway_winners: GiveawayWinners | None = None,
        invoice: Invoice | None = None,
        paid_media: PaidMediaInfo | None = None,
        checklist: Checklist | None = None,
        live_photo: LivePhoto | None = None,
        widget: Widget | None = None,
        has_media_spoiler: bool | None = None,
    ) -> None:
        self.origin = origin
        self.chat = chat
        self.message_id = message_id
        self.media = media
        self.photo = photo
        self.video = video
        self.audio = audio
        self.voice = voice
        self.animation = animation
        self.document = document
        self.sticker = sticker
        self.video_note = video_note
        self.poll = poll
        self.location = location
        self.venue = venue
        self.contact = contact
        self.dice = dice
        self.game = game
        self.web_page = web_page
        self.story = story
        self.giveaway = giveaway
        self.giveaway_winners = giveaway_winners
        self.invoice = invoice
        self.paid_media = paid_media
        self.checklist = checklist
        self.live_photo = live_photo
        self.widget = widget
        self.has_media_spoiler = has_media_spoiler

    @classmethod
    def _from_dict(
        cls, client: Client | None, data: dict[str, Any] | None
    ) -> ExternalReplyInfo | None:
        if not data:
            return None
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        return cls(
            origin=MessageOrigin._from_dict(client, data.get("origin")),
            chat=chat,
            message_id=data.get("message_id"),
            **media_fields(client, data),
        )
