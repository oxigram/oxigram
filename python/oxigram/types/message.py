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
from .bot_services import (
    CommunityChatAdded,
    CommunityChatJoined,
    CommunityChatRemoved,
    ManagedBotCreated,
    TonWalletTransfer,
)
from .chat import Chat
from .chat_events import (
    ChatBackground,
    ChatOwnerChanged,
    ChatOwnerLeft,
    DirectMessagePriceChanged,
    MessageAutoDeleteTimerChanged,
    PaidMessagePriceChanged,
    PaidMessagesWaived,
    ProximityAlertTriggered,
    WriteAccessAllowed,
)
from .checklist import Checklist, ChecklistTasksAdded, ChecklistTasksDone
from .contact import Contact
from .dice import Dice
from .external_reply import ExternalReplyInfo, media_fields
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
from .gifts import GiftInfo, UniqueGiftInfo
from .giveaway import (
    ChatBoostAdded,
    Giveaway,
    GiveawayCompleted,
    GiveawayCreated,
    GiveawayWinners,
)
from .inline_keyboard import InlineKeyboardMarkup
from .link_preview import LinkPreviewOptions
from .live_photo import LivePhoto
from .location import Location
from .message_entity import MessageEntity
from .message_origin import MessageOrigin
from .object import pyrogram_dump
from .passport import PassportData
from .payments import (
    Invoice,
    PaidMediaInfo,
    RefundedPayment,
    SuccessfulPayment,
)
from .photo import Photo
from .poll import Poll, PollOptionAdded, PollOptionDeleted
from .reading import FactCheck
from .reply import ReplyParameters, TextQuote
from .reply_keyboard import ReplyKeyboardMarkup, ReplyMarkup, reply_markup_from_dict
from .rich_message import RichMessage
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
from .suggested_posts import (
    DirectMessagesTopic,
    SuggestedPostApprovalFailed,
    SuggestedPostApproved,
    SuggestedPostDeclined,
    SuggestedPostInfo,
    SuggestedPostPaid,
    SuggestedPostParameters,
    SuggestedPostRefunded,
)
from .update import Update
from .user import User
from .venue import Venue
from .web_page import WebPage
from .widgets import Widget

if TYPE_CHECKING:
    from collections.abc import Callable

    from ..client import Client
    from .payment_queries import LabeledPrice
    from .poll import InputPollOption

log = logging.getLogger(__name__)

# Service kinds past Pyrogram 2.0.106: the schema key (also the attribute)
# and what builds its value.
SERVICE_PARSERS: dict[str, Callable[[Client | None, dict[str, Any]], Any]] = {
    "giveaway_created": GiveawayCreated._from_dict,
    "giveaway_completed": GiveawayCompleted._from_dict,
    "boost_added": ChatBoostAdded._from_dict,
    "successful_payment": SuccessfulPayment._from_dict,
    "refunded_payment": RefundedPayment._from_dict,
    "gift": GiftInfo._from_dict,
    "unique_gift": UniqueGiftInfo._from_dict,
    "gift_upgrade_sent": GiftInfo._from_dict,
    "checklist_tasks_done": ChecklistTasksDone._from_dict,
    "checklist_tasks_added": ChecklistTasksAdded._from_dict,
    "poll_option_added": PollOptionAdded._from_dict,
    "poll_option_deleted": PollOptionDeleted._from_dict,
    "chat_background_set": ChatBackground._from_dict,
    "write_access_allowed": WriteAccessAllowed._from_dict,
    "proximity_alert_triggered": ProximityAlertTriggered._from_dict,
    "message_auto_delete_timer_changed": MessageAutoDeleteTimerChanged._from_dict,
    "chat_owner_left": ChatOwnerLeft._from_dict,
    "chat_owner_changed": ChatOwnerChanged._from_dict,
    "paid_message_price_changed": PaidMessagePriceChanged._from_dict,
    "direct_message_price_changed": DirectMessagePriceChanged._from_dict,
    "paid_messages_waived": PaidMessagesWaived._from_dict,
    "suggested_post_approved": SuggestedPostApproved._from_dict,
    "suggested_post_approval_failed": SuggestedPostApprovalFailed._from_dict,
    "suggested_post_declined": SuggestedPostDeclined._from_dict,
    "suggested_post_paid": SuggestedPostPaid._from_dict,
    "suggested_post_refunded": SuggestedPostRefunded._from_dict,
    "managed_bot_created": ManagedBotCreated._from_dict,
    "community_chat_added": CommunityChatAdded._from_dict,
    "community_chat_removed": CommunityChatRemoved._from_dict,
    "community_chat_joined": CommunityChatJoined._from_dict,
    "ton_wallet_transfer": TonWalletTransfer._from_dict,
    "passport_data": PassportData._from_dict,
}


def _obj_json(obj: Any) -> Any:
    """Best-effort dict form for nested objects (``json()`` or the raw value)."""
    if obj is None or isinstance(obj, (str, int, float, bool, list)):
        return obj
    json_method = getattr(obj, "json", None)
    if callable(json_method):
        return json_method()
    return str(obj)


class Message(Update):
    """A message in a chat: text, media, or a service message.

    Handlers receive messages bound to their client, so the bound methods
    (:meth:`reply_text`, :meth:`edit_text`, :meth:`download`, ...) work on
    them directly. Attributes a message doesn't use are ``None`` (``False``
    for a few flags), so checks like ``if message.photo:`` work on any
    message.
    ``str(message)`` prints Pyrogram's JSON dump, and two messages are equal
    when they have the same chat and id.

    Under the ``pyrogram`` and ``hydrogram`` shims, which keep Pyrogram
    2.0.106's behavior, a few attributes read as they did there; each says
    how below.

    Attributes:
        id (int): The message's id, unique within its chat. ``None`` for an ephemeral
            message, which ``ephemeral_message_id`` addresses instead.
        text (str): The text, for a text message (a message with a link preview
            included). ``None`` for media messages, whose text is ``caption``.
            It is a ``str`` with ``.html`` and ``.markdown`` properties that give
            the text back with its formatting as HTML or Markdown.
        caption (str): The caption, for a media message that has one. Like
            ``text``, it has ``.html`` and ``.markdown`` properties.
        date (datetime): When the message was sent, in local time. ``None`` for
            empty messages.
        outgoing (bool): Whether this account sent the message.
        service (MessageServiceType): For a service message (members joined,
            the title changed, a message was pinned, ...), which kind it is; the
            attribute of the same name holds its details. ``None`` for other
            messages. Under the shims, kinds Pyrogram 2.0.106 didn't know (forum
            topic events, shared users and chats) leave it ``None``.
        empty (bool): Whether the message doesn't exist (it was deleted, or
            never was). Only ``id`` is set then.
        chat (Chat): The chat the message belongs to.
        from_user (User): The user who sent the message. ``None`` when it was
            sent on behalf of a chat (a channel post, or an anonymous group
            admin's message), which sets ``sender_chat`` instead.
        sender_chat (Chat): The chat the message was sent on behalf of, such as
            the channel of a channel post or the group of an anonymous admin.
            ``None`` for messages sent by a user.
        reply_to_message_id (int): The id of the message this one replies to.
            ``None`` unless the message is a reply. In a forum topic, a message
            that replies to no other one holds the id of the topic's first
            message.
        reply_to_message (Message): The message this one replies to, found when
            the message is received: in the client's message cache, else fetched
            from Telegram. Its own ``reply_to_message`` is not filled. ``None``
            unless the message is a reply, when the replied-to message no longer
            exists, for service and empty messages, and when the message was
            built without looking up replies.
        media (MessageMediaType): For a media message, which kind of media it
            holds; the attribute of the same name (``photo``, ``video``, ...)
            holds the media itself. ``None`` for text and service messages and
            for media oxigram has no type for. ``True`` for a document that
            arrived without its file details. Under the shims, kinds Pyrogram
            2.0.106 didn't know (:attr:`~oxigram.enums.MessageMediaType.STORY`)
            leave it ``None``, and the caption reads as ``text`` (its entities as
            ``entities``), as the message would without the media. A live photo
            is :attr:`~oxigram.enums.MessageMediaType.LIVE_PHOTO`, its still in
            ``photo`` too, as in the Bot API; under the shims it is the
            :attr:`~oxigram.enums.MessageMediaType.PHOTO` Pyrogram saw.
        photo (Photo): The photo, for a photo message. ``None`` otherwise.
        video (Video): The video, for a video message. ``None`` otherwise.
        audio (Audio): The audio file, for an audio message. ``None`` otherwise.
        voice (Voice): The voice note, for a voice message. ``None`` otherwise.
        animation (Animation): The animation, for an animation (GIF) message.
            ``None`` otherwise.
        document (Document): The file, for a message holding a file of no more
            specific kind. ``None`` otherwise.
        sticker (Sticker): The sticker, for a sticker message. ``None``
            otherwise.
        video_note (VideoNote): The round video note, for a video note message.
            ``None`` otherwise.
        poll (Poll): The poll, for a poll message. ``None`` otherwise. Under the
            shims, the entity kinds Pyrogram 2.0.106 didn't know are mapped in
            its ``explanation_entities`` as in ``entities``.
        location (Location): The location, for a location message, live ones
            included (with ``live_period`` set). ``None`` otherwise. Under the
            shims a live location leaves it and ``media`` ``None``, as in
            Pyrogram 2.0.106.
        venue (Venue): The venue, for a venue message. ``None`` otherwise.
        contact (Contact): The contact, for a shared contact. ``None`` otherwise.
        dice (Dice): The dice (or other animated emoji) and the value it rolled.
            ``None`` otherwise.
        game (Game): The game, for a game message. ``None`` otherwise.
        web_page (WebPage): The link preview, for a text message that shows one.
            ``None`` otherwise, including while Telegram is still building the
            preview.
        reply_markup (ReplyMarkup): The keyboard sent with the message: an inline
            keyboard, a custom reply keyboard, or an instruction to remove the
            reply keyboard or force a reply. ``None`` without one.
        entities (list[MessageEntity]): The formatting of ``text`` (bold,
            links, mentions, ...). Under the shims, entity kinds Pyrogram 2.0.106
            didn't know are mapped: expandable blockquotes read as plain
            blockquotes, and date-time entities are dropped.
        caption_entities (list[MessageEntity]): The formatting of ``caption``,
            mapped under the shims as ``entities`` is. ``None`` for messages
            without a caption.
        has_media_spoiler (bool): Whether the media is covered by a spoiler
            animation until tapped.
        mentioned (bool): Whether the message mentions this account.
        via_bot (User): The bot whose inline result was sent as this message.
            ``None`` otherwise.
        forward_origin (MessageOrigin): For a forwarded message, where the
            original came from: a user, a user who hides their account, a group's
            anonymous admin or a channel post, with when it was sent. ``None``
            unless the message is a forward. It holds what the ``forward_*``
            attributes split up.
        forward_date (datetime): For a forwarded message, when the original was
            sent, in local time. ``None`` unless the message is a forward.
        forward_from (User): For a forwarded message, the user who sent the
            original. ``None`` when it came from a chat (see
            ``forward_from_chat``) or its sender hides their account in forwards
            (see ``forward_sender_name``).
        forward_sender_name (str): For a message forwarded from a user who hides
            their account in forwards, that user's name.
        forward_from_chat (Chat): For a message forwarded from a channel, or
            from a message sent on behalf of a chat, that chat.
        forward_from_message_id (int): For a message forwarded from a channel,
            the original post's id there.
        forward_signature (str): For a message forwarded from a channel, the
            original post's author signature, if it had one.
        edit_date (datetime): When the message was last edited, in local time.
            ``None`` if it never was.
        views (int): How many times the message was viewed, for channel posts.
        forwards (int): How many times the message was forwarded, for channel
            posts.
        author_signature (str): The signature of the post's author, for a
            channel post that has one.
        has_protected_content (bool): Whether the message can't be forwarded or
            saved.
        new_chat_members (list[User]): For a service message, the users who
            joined or were added. ``None`` otherwise.
        left_chat_member (User): For a service message, the user who left or was
            removed. ``None`` otherwise.
        new_chat_title (str): For a service message, the chat's new title.
            ``None`` otherwise.
        new_chat_photo (Photo): For a service message, the chat's new photo.
            ``None`` otherwise.
        delete_chat_photo (bool): ``True`` for the service message of a removed
            chat photo. ``None`` otherwise.
        group_chat_created (bool): ``True`` for the service message of a newly
            created basic group. ``None`` otherwise.
        supergroup_chat_created (bool): Never set by oxigram, so always
            ``None``: the creation of a supergroup sets ``channel_chat_created``.
        channel_chat_created (bool): ``True`` for the service message of a newly
            created channel or supergroup. ``None`` otherwise.
        migrate_to_chat_id (int): For the service message of a basic group
            upgraded to a supergroup, the supergroup's id. ``None`` otherwise.
        migrate_from_chat_id (int): For the service message of a supergroup
            upgraded from a basic group, the basic group's id. ``None``
            otherwise.
        pinned_message (Message): For the service message of a pin, the message
            that was pinned, found like ``reply_to_message``. ``None`` otherwise,
            or when the pinned message no longer exists.
        game_high_score (int): For a game score service message, the score
            reached. ``None`` otherwise.
        video_chat_started (VideoChatStarted): Set on the service message of a
            video chat that started. ``None`` otherwise.
        video_chat_ended (VideoChatEnded): For the service message of a video
            chat that ended, how long it lasted. ``None`` otherwise.
        video_chat_scheduled (VideoChatScheduled): For the service message of a
            scheduled video chat, when it starts. ``None`` otherwise.
        video_chat_members_invited (VideoChatMembersInvited): For a service
            message, the users invited to the video chat. ``None`` otherwise.
        web_app_data (WebAppData): For a service message, the data a Web App
            sent the bot. ``None`` otherwise.
        reactions (MessageReactions): The reactions the message got. ``None``
            when it has none.
        reply_to_top_message_id (int): For a reply inside a thread (a forum
            topic or a channel post's comments), the id of the thread's first
            message. ``None`` otherwise.
        message_thread_id (int): The thread the message belongs to, by the id of
            its first message: in a forum, the message's topic. ``None`` outside
            threads.
        is_topic_message (bool): ``True`` for a message in a forum topic.
            ``None`` otherwise.
        quote (TextQuote): The part of the replied-to message this reply quotes.
            ``None`` unless the reply quotes. Under the shims, its entities are
            mapped as ``entities`` is.
        external_reply (ExternalReplyInfo): For a reply to a message in another
            chat (or one the reply can't reach here), that message's origin and
            media. ``None`` otherwise.
        reply_to_story (Story): For a reply to a story, the story: its ``id``
            and ``chat``, the rest unset. ``None`` otherwise.
        reply_to_checklist_task_id (int): For a reply to a checklist, the id of the task
            it replies to. ``None`` otherwise.
        reply_to_poll_option_id (str): For a reply to a poll, the
            :attr:`~oxigram.types.PollOption.persistent_id` of the option it replies to.
            ``None`` otherwise.
        story (Story): The story, for a message that shares one. ``None``
            otherwise.
        effect_id (int): The id of the message effect (an animation played when
            the message is shown) sent with it. ``None`` without one.
        sender_boost_count (int): How many times the sender boosted the
            supergroup, when they did. ``None`` otherwise.
        sender_tag (str): The sender's tag in the supergroup (a member's tag, or
            an admin's custom title). ``None`` without one.
        sender_business_bot (User): The bot that sent the message on behalf of
            the business account it manages. ``None`` otherwise.
        is_from_offline (bool): Whether the message was sent automatically, by
            a business account's away or greeting message, or as a scheduled
            message.
        paid_star_count (int): How many Telegram Stars the sender paid to send
            the message, in a chat that charges for messages. ``None`` otherwise.
        is_paid_post (bool): Whether the message is a paid post (a suggested
            post that was paid for). It must not be deleted for 24 hours, or the
            payment is refunded.
        show_caption_above_media (bool): Whether the caption is shown above the
            media instead of below it.
        link_preview_options (LinkPreviewOptions): How the link preview is
            shown, for a message with one. ``None`` otherwise.
        forum_topic_created (ForumTopicCreated): For a service message, the
            forum topic that was created. ``None`` otherwise.
        forum_topic_edited (ForumTopicEdited): For a service message, how the
            forum topic was edited. ``None`` otherwise.
        forum_topic_closed (ForumTopicClosed): Set on the service message of a
            forum topic that was closed. ``None`` otherwise.
        forum_topic_reopened (ForumTopicReopened): Set on the service message of
            a forum topic that was reopened. ``None`` otherwise.
        general_forum_topic_hidden (GeneralForumTopicHidden): Set on the service
            message of the General topic being hidden. ``None`` otherwise.
        general_forum_topic_unhidden (GeneralForumTopicUnhidden): Set on the
            service message of the General topic being shown again. ``None``
            otherwise.
        users_shared (UsersShared): For a service message, the users picked with
            a ``request_users`` button. ``None`` otherwise.
        chat_shared (ChatShared): For a service message, the chat picked with a
            ``request_chat`` button. ``None`` otherwise.
        giveaway (Giveaway): The giveaway, for a message announcing one. ``None``
            otherwise.
        giveaway_winners (GiveawayWinners): The results of a giveaway with public
            winners. ``None`` otherwise.
        giveaway_created (GiveawayCreated): For a service message, the giveaway that was
            scheduled. ``None`` otherwise.
        giveaway_completed (GiveawayCompleted): For a service message, the giveaway
            without public winners that ended. ``None`` otherwise.
        boost_added (ChatBoostAdded): For a service message, the boosts a user added to
            the chat. ``None`` otherwise.
        invoice (Invoice): The invoice, for a message asking for a payment. ``None``
            otherwise.
        paid_media (PaidMediaInfo): The paid media, for a message holding media to be
            paid for in Telegram Stars. ``None`` otherwise.
        successful_payment (SuccessfulPayment): For a service message, the payment that
            went through. ``None`` otherwise.
        refunded_payment (RefundedPayment): For a service message, the payment that was
            refunded. ``None`` otherwise.
        gift (GiftInfo): For a service message, the regular gift that was sent or
            received. ``None`` otherwise.
        unique_gift (UniqueGiftInfo): For a service message, the unique gift that was
            sent or received. ``None`` otherwise.
        gift_upgrade_sent (GiftInfo): For a service message, the gift whose upgrade was
            paid for after it was sent. ``None`` otherwise.
        live_photo (LivePhoto): The live photo, for a live photo message, whose still is
            also in ``photo``. ``None`` otherwise.
        checklist (Checklist): The checklist, for a checklist message. ``None``
            otherwise.
        checklist_tasks_done (ChecklistTasksDone): For a service message, the tasks of a
            checklist marked as done or not done. ``None`` otherwise.
        checklist_tasks_added (ChecklistTasksAdded): For a service message, the tasks
            added to a checklist. ``None`` otherwise.
        poll_option_added (PollOptionAdded): For a service message, the option added to
            a poll. ``None`` otherwise.
        poll_option_deleted (PollOptionDeleted): For a service message, the option
            deleted from a poll. ``None`` otherwise.
        chat_background_set (ChatBackground): For a service message, the background set
            in the chat. ``None`` otherwise.
        write_access_allowed (WriteAccessAllowed): For a service message, how a user
            allowed the bot to write to them. ``None`` otherwise.
        proximity_alert_triggered (ProximityAlertTriggered): For a service message, the
            users and distance of a triggered proximity alert. ``None`` otherwise.
        message_auto_delete_timer_changed (MessageAutoDeleteTimerChanged): For a service
            message, the chat's new auto-delete timer. ``None`` otherwise.
        chat_owner_left (ChatOwnerLeft): For a service message, the owner leaving the
            chat, and who takes over. ``None`` otherwise.
        chat_owner_changed (ChatOwnerChanged): For a service message, the chat's new
            owner. ``None`` otherwise.
        paid_message_price_changed (PaidMessagePriceChanged): For a service message, the
            new price of messages in the supergroup. ``None`` otherwise.
        direct_message_price_changed (DirectMessagePriceChanged): For a service message,
            the new price of direct messages to the channel. ``None`` otherwise.
        paid_messages_waived (PaidMessagesWaived): For a service message, the sender
            using a link to message without paying Telegram Stars. ``None`` otherwise.
        suggested_post_info (SuggestedPostInfo): For a suggested post, its state, price
            and send date. ``None`` otherwise.
        direct_messages_topic (DirectMessagesTopic): For a message in a channel's direct
            messages chat, the topic (the conversation with one user) it belongs to.
            ``None`` otherwise.
        suggested_post_approved (SuggestedPostApproved): For a service message, the
            suggested post approved. ``None`` otherwise.
        suggested_post_approval_failed (SuggestedPostApprovalFailed): For a service
            message, the suggested post whose approval failed. ``None`` otherwise.
        suggested_post_declined (SuggestedPostDeclined): For a service message, the
            suggested post declined. ``None`` otherwise.
        suggested_post_paid (SuggestedPostPaid): For a service message, the payment
            received for a suggested post. ``None`` otherwise.
        suggested_post_refunded (SuggestedPostRefunded): For a service message, the
            refund of a suggested post's payment. ``None`` otherwise.
        managed_bot_created (ManagedBotCreated): For a service message, the bot created
            to be managed by the current bot. ``None`` otherwise.
        community_chat_added (CommunityChatAdded): For a service message, the community
            the chat or bot was added to. ``None`` otherwise.
        community_chat_removed (CommunityChatRemoved): For a service message, the chat
            or bot removed from its community. ``None`` otherwise.
        community_chat_joined (CommunityChatJoined): For a service message, the
            community a user joined the chat from. ``None`` otherwise.
        ton_wallet_transfer (TonWalletTransfer): For a service message, the transfer
            with a TON wallet. ``None`` otherwise.
        passport_data (PassportData): For a service message, the Telegram Passport
            data a user shared with the bot. ``None`` otherwise.
        business_connection_id (str): The id of the business connection the message
            arrived through, for messages of a connected business account
            (:attr:`Client.on_business_message`). ``None`` otherwise.
        fact_check (FactCheck): The fact check Telegram added to the channel post, for
            users in the countries it applies to. ``None`` without one.
        guest_query_id (str): For a message that summoned the bot in a chat it is not a
            member of (:attr:`Client.on_guest_message`), the id of the guest query to
            answer with :meth:`Client.answer_guest_query`. Such a message lives in the
            chat the bot was summoned to, apart from any other chat with the same id.
            ``None`` otherwise. New in oxigram, past Pyrogram 2.0.106.
        guest_bot_caller_user (User): For a message a guest bot sent, the user whose
            message summoned it. ``None`` otherwise. New in oxigram, past Pyrogram
            2.0.106.
        guest_bot_caller_chat (Chat): For a message a guest bot sent, the chat whose
            message summoned it. ``None`` otherwise. New in oxigram, past Pyrogram
            2.0.106.
        ephemeral_message_id (int): For an ephemeral message, one only its receiver and
            the bot see, its id in the chat: such a message has no ``id``. Edit it with
            :meth:`Client.edit_ephemeral_message_text` and the like, delete it with
            :meth:`Client.delete_ephemeral_message`, and reply to it with
            :attr:`~oxigram.types.ReplyParameters.ephemeral_message_id`. The id may be reused
            once the message is deleted or expires. ``None`` otherwise. New in oxigram,
            past Pyrogram 2.0.106.
        receiver_user (User): For an ephemeral message, the user who received it.
            ``None`` otherwise. New in oxigram, past Pyrogram 2.0.106.
        rich_message (RichMessage): A rich message's content: its blocks of structured
            text and media. The message's ``text`` keeps the plain text Telegram sends
            along with it. New in oxigram, past Pyrogram 2.0.106.
        widget (Widget): The HTML widget, for a widget message. ``None`` otherwise.
            New in oxigram, past Pyrogram 2.0.106.
        media_group_id (str): The id of the album the message is part of, the
            same on every message of the album. ``None`` outside albums.
        scheduled (bool): Whether the message is scheduled and not sent yet:
            ``True`` for messages that reach handlers as new scheduled messages.
        from_scheduled (bool): Whether the message was sent from the scheduled
            messages, once its time came.
        command (list[str]): Set by :func:`~oxigram.filters.command` when it
            matches: the command, then its arguments. ``None`` otherwise.
        matches (list): Set by :func:`~oxigram.filters.regex` when it matches:
            the :class:`re.Match` objects found. ``None`` otherwise.
    """

    def __init__(self, *, client: Client | None = None, **kwargs: Any) -> None:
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
        self.forward_origin: MessageOrigin | None = None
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
        self._reply_id: int | None = None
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
        self.external_reply: ExternalReplyInfo | None = None
        self.reply_to_story: Story | None = None
        self.reply_to_checklist_task_id: int | None = None
        self.reply_to_poll_option_id: str | None = None
        self.story: Story | None = None
        self.effect_id: int | None = None
        self.sender_boost_count: int | None = None
        self.sender_tag: str | None = None
        self.sender_business_bot: User | None = None
        self.is_from_offline: bool | None = None
        self.paid_star_count: int | None = None
        self.is_paid_post: bool | None = None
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
        self.giveaway: Giveaway | None = None
        self.giveaway_winners: GiveawayWinners | None = None
        self.giveaway_created: GiveawayCreated | None = None
        self.giveaway_completed: GiveawayCompleted | None = None
        self.boost_added: ChatBoostAdded | None = None
        self.invoice: Invoice | None = None
        self.paid_media: PaidMediaInfo | None = None
        self.successful_payment: SuccessfulPayment | None = None
        self.refunded_payment: RefundedPayment | None = None
        self.gift: GiftInfo | None = None
        self.unique_gift: UniqueGiftInfo | None = None
        self.gift_upgrade_sent: GiftInfo | None = None
        self.live_photo: LivePhoto | None = None
        self.checklist: Checklist | None = None
        self.checklist_tasks_done: ChecklistTasksDone | None = None
        self.checklist_tasks_added: ChecklistTasksAdded | None = None
        self.poll_option_added: PollOptionAdded | None = None
        self.poll_option_deleted: PollOptionDeleted | None = None
        self.chat_background_set: ChatBackground | None = None
        self.write_access_allowed: WriteAccessAllowed | None = None
        self.proximity_alert_triggered: ProximityAlertTriggered | None = None
        self.message_auto_delete_timer_changed: MessageAutoDeleteTimerChanged | None = None
        self.chat_owner_left: ChatOwnerLeft | None = None
        self.chat_owner_changed: ChatOwnerChanged | None = None
        self.paid_message_price_changed: PaidMessagePriceChanged | None = None
        self.direct_message_price_changed: DirectMessagePriceChanged | None = None
        self.paid_messages_waived: PaidMessagesWaived | None = None
        self.suggested_post_info: SuggestedPostInfo | None = None
        self.direct_messages_topic: DirectMessagesTopic | None = None
        self.suggested_post_approved: SuggestedPostApproved | None = None
        self.suggested_post_approval_failed: SuggestedPostApprovalFailed | None = None
        self.suggested_post_declined: SuggestedPostDeclined | None = None
        self.suggested_post_paid: SuggestedPostPaid | None = None
        self.suggested_post_refunded: SuggestedPostRefunded | None = None
        self.managed_bot_created: ManagedBotCreated | None = None
        self.community_chat_added: CommunityChatAdded | None = None
        self.community_chat_removed: CommunityChatRemoved | None = None
        self.community_chat_joined: CommunityChatJoined | None = None
        self.ton_wallet_transfer: TonWalletTransfer | None = None
        self.passport_data: PassportData | None = None
        self.business_connection_id: str | None = None
        self.fact_check: FactCheck | None = None
        self.guest_query_id: str | None = None
        self.guest_bot_caller_user: User | None = None
        self.guest_bot_caller_chat: Chat | None = None
        self.ephemeral_message_id: int | None = None
        self.receiver_user: User | None = None
        self.rich_message: RichMessage | None = None
        self.widget: Widget | None = None
        self.media_group_id: str | None = None
        self.scheduled: bool | None = None
        self.from_scheduled: bool | None = None
        self.command: Any | None = None
        self.matches: Any | None = None
        self.__dict__.update(kwargs)
        if client is not None:
            self.bind(client)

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
        self.reply_to_message_id = self._reply_id = data.get("reply_to_message_id")
        if is_legacy(client) and data.get("service_message"):
            # Pyrogram 2.0.106 gave service messages no reply id, so
            # `filters.reply` skipped pins and game scores; `_reply_id` still
            # finds the pinned or game message
            self.reply_to_message_id = None
        self.mentioned = data.get("mentioned")
        self.from_scheduled = data.get("from_scheduled")
        self.scheduled = bool(data.get("scheduled"))
        self.has_protected_content = data.get("has_protected_content")
        self.media_group_id = data.get("media_group_id")
        if is_legacy(client) and self.media_group_id is not None:
            # Pyrogram 2.0.106 gave the raw grouped id, an int
            self.media_group_id = int(self.media_group_id)  # type: ignore[assignment]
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
        self.forward_origin = MessageOrigin._from_dict(client, data.get("forward_origin"))
        self.new_chat_members = [
            user
            for member in data.get("new_chat_members") or []
            if (user := User._parse(client, member)) is not None
        ] or None
        if is_legacy(client) and data.get("joined_by_request"):
            # Pyrogram 2.0.106 saw no new member in an approved join request
            self.service = self.new_chat_members = None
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
        self.quote = TextQuote._from_dict(data.get("quote"), client)
        self.external_reply = ExternalReplyInfo._from_dict(client, data.get("external_reply"))
        reply_to_story = data.get("reply_to_story")
        self.reply_to_story = Story._parse(client, reply_to_story) if reply_to_story else None
        self.reply_to_checklist_task_id = data.get("reply_to_checklist_task_id")
        self.reply_to_poll_option_id = data.get("reply_to_poll_option_id")
        if self.quote is not None:
            self.quote.entities = legacy_entities(client, self.quote.entities)
        self.effect_id = data.get("effect_id")
        self.show_caption_above_media = bool(data.get("show_caption_above_media"))
        self.sender_boost_count = data.get("sender_boost_count")
        self.sender_tag = data.get("sender_tag")
        self.sender_business_bot = User._parse(client, data.get("sender_business_bot"))
        self.business_connection_id = data.get("business_connection_id")
        self.guest_query_id = data.get("guest_query_id")
        self.ephemeral_message_id = data.get("ephemeral_message_id")
        self.receiver_user = User._parse(client, data.get("receiver_user"))
        self.guest_bot_caller_user = User._parse(client, data.get("guest_bot_caller_user"))
        self.guest_bot_caller_chat = Chat._from_dict(data.get("guest_bot_caller_chat"))
        self.is_from_offline = bool(data.get("is_from_offline"))
        self.paid_star_count = data.get("paid_star_count")
        self.fact_check = FactCheck._from_dict(client, data.get("fact_check"))
        self.rich_message = RichMessage._from_dict(client, data.get("rich_message"))
        self.is_paid_post = bool(data.get("is_paid_post"))
        self.suggested_post_info = SuggestedPostInfo._from_dict(data.get("suggested_post_info"))
        self.direct_messages_topic = DirectMessagesTopic._from_dict(
            client, data.get("direct_messages_topic")
        )
        self.link_preview_options = LinkPreviewOptions._from_dict(data.get("link_preview_options"))
        for key, service_cls in TOPIC_SERVICE_TYPES.items():
            value = data.get(key)
            setattr(self, key, service_cls(**value) if value is not None else None)
        self._pinned_message_id = data.get("pinned_message_id")
        self.users_shared = UsersShared._from_dict(data.get("users_shared"))
        self.chat_shared = ChatShared._from_dict(data.get("chat_shared"))
        for key, parse in SERVICE_PARSERS.items():
            value = data.get(key)
            setattr(self, key, parse(client, value) if value is not None else None)
        for key, value in media_fields(client, data).items():
            setattr(self, key, value)
        # Entities follow the body: caption entities when the core routed
        # the body to `caption`, text entities otherwise.
        entities = legacy_entities(
            client, [MessageEntity(**entity) for entity in data.get("entities") or []]
        )
        if self.caption is not None:
            self.caption_entities = entities
        else:
            self.entities = entities
        if self.poll is not None and self.caption is not None:
            # a poll's caption is its description
            self.poll.description = self.caption
            self.poll.description_entities = list(entities) if entities else None
        if (
            is_legacy(client)
            and self.media is MessageMediaType.LOCATION
            and self.location is not None
            and self.location.live_period is not None
        ):
            # Pyrogram 2.0.106 had no live locations: no media there, and the
            # body is text
            self.media = self.location = None
            if self.caption is not None:
                self.text, self.caption = self.caption, None
                self.entities, self.caption_entities = self.caption_entities, None
        if is_legacy(client) and self.media is MessageMediaType.LIVE_PHOTO:
            # Pyrogram saw a live photo as the photo it carries
            self.media = MessageMediaType.PHOTO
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
            self.text = Str._received(client, self.text, entities)
        if self.caption:
            self.caption = Str._received(client, self.caption, entities)
        self.reply_markup = reply_markup_from_dict(data.get("reply_markup"), client)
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
        if self.poll is not None and client is not None:
            # stickers attached to the poll's options
            for media in (self.poll.media, *(option.media for option in self.poll.options or [])):
                if media is not None and media.sticker is not None:
                    await media.sticker._resolve_set_name(client)
        if self.service is MessageServiceType.PINNED_MESSAGE and replies > 0:
            # the pinned message is the one this service message replies to
            self.pinned_message = await self._fetch_replied(client)
        if (
            is_legacy(client)
            and self.service is MessageServiceType.GAME_HIGH_SCORE
            and self._reply_id is not None
            and replies > 0
        ):
            # Pyrogram set the game message as a score's reply
            self.reply_to_message = await self._fetch_replied(client)
        if (
            self.giveaway_completed is not None
            and self.reply_to_message_id is not None
            and replies > 0
        ):
            # the giveaway is the message this service message replies to
            self.giveaway_completed.giveaway_message = await self._fetch_replied(client)
        checklist_service = self.checklist_tasks_done or self.checklist_tasks_added
        if checklist_service is not None and self.reply_to_message_id is not None and replies > 0:
            # the checklist is the message this service message replies to
            checklist_service.checklist_message = await self._fetch_replied(client)
        poll_service = self.poll_option_added or self.poll_option_deleted
        if poll_service is not None and self.reply_to_message_id is not None and replies > 0:
            # the poll is the message this service message replies to
            poll_service.poll_message = await self._fetch_replied(client)
        suggested_post_service = (
            self.suggested_post_approved
            or self.suggested_post_approval_failed
            or self.suggested_post_declined
            or self.suggested_post_paid
            or self.suggested_post_refunded
        )
        if (
            suggested_post_service is not None
            and self.reply_to_message_id is not None
            and replies > 0
        ):
            # the suggested post is the message this service message replies to
            suggested_post_service.suggested_post_message = await self._fetch_replied(client)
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
        reply_id = self.reply_to_message_id or self._reply_id or self._pinned_message_id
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
        """Whether the message was received rather than sent (``not outgoing``)."""
        return not self.outgoing

    @property
    def client(self) -> Client:
        """The client this message is bound to.

        Received messages are bound by the dispatcher; one built by hand (or
        unpickled) can be bound with :meth:`bind`. Reading it on an unbound
        message raises :class:`ConnectionError`, and so does every bound method.
        """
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

    def _business_args(self) -> dict[str, Any]:
        """``business_connection_id`` for a bound call on a business message,
        which goes through the same connection (empty for other messages)."""
        if self.business_connection_id:
            return {"business_connection_id": self.business_connection_id}
        return {}

    def _reply_args(
        self,
        quote: bool | None,
        reply_to_message_id: int | None,
        kwargs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Target chat and reply id for a ``reply_*`` call, applying the quote
        rule, keeping the reply in the message's forum topic. With the call's
        other ``kwargs``, it also sends through the message's business
        connection and to its direct messages topic. The call's own
        ``kwargs`` win over all three."""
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
        # quoting it land in the General topic: the reply stays in the topic,
        # unless the call names its own.
        if (
            self.is_topic_message
            and self.message_thread_id
            and not is_legacy(self._client)
            and "message_thread_id" not in (kwargs or {})
        ):
            args["message_thread_id"] = self.message_thread_id
        if kwargs is not None:
            extra = self._business_args()
            # Past Pyrogram 2.0.106, which knew no direct messages chats: the
            # reply stays in this message's topic.
            topic = self.direct_messages_topic
            if topic is not None and topic.topic_id and not is_legacy(self._client):
                extra["direct_messages_topic_id"] = topic.topic_id
            for key, value in extra.items():
                if key not in kwargs:
                    args[key] = value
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
        """Reply to this message with text.

        A shortcut for :meth:`Client.send_message` that sends to this message's
        chat and, outside private chats, replies to this message. ``reply`` is an alias.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            text: The message text.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
                (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
            entities: Formatting entities to send with ``text``, instead of
                parsing it. ``text`` is then sent verbatim.
            disable_web_page_preview: Send no link preview. Can't be combined
                with ``link_preview_options``.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            schedule_date: When to send the message, instead of now. Telegram
                holds it in the chat's scheduled messages until then.
            protect_content: Keep the message from being forwarded or saved.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_message`, such as
                ``link_preview_options`` or ``message_effect_id``. Pass ``quote=False``
                with ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).

        Example:
            ```python
            # answer in the same chat (replying to it outside private chats)
            await message.reply_text("Hello!")

            # never reply to it; formatting follows the client's parse mode
            await message.reply_text("**Done**", quote=False)
            ```
        """
        return await self.client.send_message(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a photo.

        A shortcut for :meth:`Client.send_photo` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            photo: The photo to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of a photo already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the photo.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            has_spoiler: Cover the photo with a spoiler animation until it's
                tapped.
            ttl_seconds: Make the photo self-destruct: it disappears this many
                seconds after the recipient opens it.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_photo`, such as
                ``schedule_date``, ``protect_content`` or ``show_caption_above_media``.
                Pass ``quote=False`` with ``reply_parameters``, which can't be combined
                with a reply to this message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).

        Example:
            ```python
            await message.reply_photo("photo.jpg", caption="Here it is")
            ```
        """
        return await self.client.send_photo(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a file, sent as a document.

        A shortcut for :meth:`Client.send_document` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            document: The document to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of a document already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            thumb: A thumbnail for the document: a local file path, or raw bytes or a
                binary file object.
            caption: A caption for the document.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            file_name: A name for the uploaded file, instead of the one taken
                from the path or file object.
            force_document: Keep Telegram from showing the file as another kind
                of media (a video as playable, for example).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            schedule_date: When to send the message, instead of now. Telegram
                holds it in the chat's scheduled messages until then.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_document`, such as
                ``protect_content`` or ``message_effect_id``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_document(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a video.

        A shortcut for :meth:`Client.send_video` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            video: The video to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of a video already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the video.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            has_spoiler: Cover the video with a spoiler animation until it's
                tapped.
            ttl_seconds: Make the video self-destruct: it disappears this many
                seconds after the recipient opens it.
            duration: The video's length, in seconds.
            width: The video's width, in pixels.
            height: The video's height, in pixels.
            thumb: A thumbnail for the video: a local file path, or raw bytes or a
                binary file object.
            supports_streaming: Mark the video as playable while it downloads.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_video`, such as
                ``file_name``, ``schedule_date`` or ``show_caption_above_media``. Pass
                ``quote=False`` with ``reply_parameters``, which can't be combined with
                a reply to this message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_video(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with an audio file.

        A shortcut for :meth:`Client.send_audio` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            audio: The audio file to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of an audio file already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the audio file.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            duration: The audio's length, in seconds.
            performer: The performer to show.
            title: The track's title to show.
            thumb: A thumbnail for the audio file: a local file path, or raw bytes or a
                binary file object.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_audio`, such as
                ``file_name``, ``schedule_date`` or ``protect_content``. Pass
                ``quote=False`` with ``reply_parameters``, which can't be combined with
                a reply to this message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_audio(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a voice note.

        A shortcut for :meth:`Client.send_voice` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            voice: The voice note to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of a voice note already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the voice note.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            duration: The voice note's length, in seconds.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_voice`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_voice(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with an animation (a GIF).

        A shortcut for :meth:`Client.send_animation` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            animation: The animation to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of an animation already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the animation.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            has_spoiler: Cover the animation with a spoiler animation until it's
                tapped.
            duration: The animation's length, in seconds.
            width: The animation's width, in pixels.
            height: The animation's height, in pixels.
            thumb: A thumbnail for the animation: a local file path, or raw bytes or a
                binary file object.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_animation`, such as
                ``unsave``, ``schedule_date`` or ``show_caption_above_media``. Pass
                ``quote=False`` with ``reply_parameters``, which can't be combined with
                a reply to this message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_animation(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        options: list[str | InputPollOption],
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
        """Reply to this message with a poll.

        A shortcut for :meth:`Client.send_poll` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            question: The poll's question.
            options: The answer options, in order: plain strings, or
                :class:`~oxigram.types.InputPollOption` objects for options with
                formatting (new in oxigram, past Pyrogram 2.0.106).
            is_anonymous: Keep the votes anonymous. ``False`` shows who voted for
                what.
            type: :attr:`~oxigram.enums.PollType.REGULAR`, the default, or
                :attr:`~oxigram.enums.PollType.QUIZ`, a poll with one correct answer.
            allows_multiple_answers: Let voters pick more than one option.
            correct_option_id: For a quiz, the 0-based index of the correct option.
            explanation: For a quiz, a text that explains the correct answer.
            explanation_parse_mode: How to parse ``explanation``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            explanation_entities: Formatting entities to send with ``explanation``,
                instead of parsing it.
            open_period: How many seconds the poll stays open after it's sent.
            close_date: When the poll closes.
            is_closed: Send the poll already closed.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            protect_content: Keep the message from being forwarded or saved.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            schedule_date: When to send the message, instead of now. Telegram
                holds it in the chat's scheduled messages until then.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_poll`, such as
                ``message_effect_id``, or the poll settings past Pyrogram 2.0.106
                (``question_entities``, ``correct_option_ids``, ``allows_revoting``,
                ``description``, ``members_only`` and the rest). Pass ``quote=False``
                with ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_poll(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a sticker.

        A shortcut for :meth:`Client.send_sticker` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            sticker: The sticker to send: a local file path, an HTTP(S) URL for Telegram
                to download, the ``file_id`` of a sticker already on Telegram, or
                raw bytes or a binary file object (its ``.name``, if any, names
                the upload).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_sticker`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_sticker(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a round video note.

        A shortcut for :meth:`Client.send_video_note` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            video_note: The video note to send: a local file path, the ``file_id`` of a video note
                already on Telegram, or raw bytes or a binary file object (its
                ``.name``, if any, names the upload). URLs are not accepted.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            duration: The video note's length, in seconds.
            length: The video's width and height, in pixels (it is square).
            thumb: A thumbnail for the video note: a local file path, or raw bytes or a
                binary file object.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            progress: A callback to follow the upload, called as
                ``progress(current, total, *progress_args)`` with the bytes sent so far
                and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the upload.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.
            **kwargs: Other keyword arguments of :meth:`Client.send_video_note`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message, or ``None`` if ``progress`` stopped the upload.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_video_note(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a location on the map.

        A shortcut for :meth:`Client.send_location` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            latitude: The location's latitude.
            longitude: The location's longitude.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_location`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_location(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a venue: a named place on the map.

        A shortcut for :meth:`Client.send_venue` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            latitude: The venue's latitude.
            longitude: The venue's longitude.
            title: The venue's name.
            address: The venue's address.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            foursquare_id: The venue's Foursquare id, if it has one.
            foursquare_type: The venue's Foursquare type, if it has one.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_venue`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_venue(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with a phone contact.

        A shortcut for :meth:`Client.send_contact` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            phone_number: The contact's phone number.
            first_name: The contact's first name.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            last_name: The contact's last name.
            vcard: More details about the contact, as a vCard.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_contact`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_contact(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with an album of photos, videos, audio files or documents.

        A shortcut for :meth:`Client.send_media_group` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            media: The album's items: :class:`~oxigram.types.InputMediaPhoto`,
                :class:`~oxigram.types.InputMediaVideo`,
                :class:`~oxigram.types.InputMediaAudio` and
                :class:`~oxigram.types.InputMediaDocument` objects, in order.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            **kwargs: Other keyword arguments of :meth:`Client.send_media_group`, such
                as ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent messages, one per item.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_media_group(
            **self._reply_args(quote, reply_to_message_id, kwargs),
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
        """Reply to this message with media already on Telegram, by its ``file_id``.

        A shortcut for :meth:`Client.send_cached_media` that sends to this message's
        chat and, outside private chats, replies to this message.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            file_id: The ``file_id`` of the media to send, of any kind (a photo, a
                video, a sticker, ...).
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            caption: A caption for the media.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_cached_media`, such
                as ``schedule_date`` or ``show_caption_above_media``. Pass
                ``quote=False`` with ``reply_parameters``, which can't be combined with
                a reply to this message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_cached_media(
            **self._reply_args(quote, reply_to_message_id, kwargs),
            file_id=file_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_chat_action(self, action: Any) -> bool:
        """Show a chat action, such as typing, in this message's chat.

        A shortcut for :meth:`Client.send_chat_action` with
        ``chat_id`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            action: The action to show, a :class:`~oxigram.enums.ChatAction`;
                :attr:`~oxigram.enums.ChatAction.CANCEL` stops the current one.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_chat_action(
            chat_id=self._bound_chat_id(), action=action, **self._business_args()
        )

    async def reply_game(
        self,
        game_short_name: str,
        quote: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: ReplyMarkup | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply to this message with a game.

        A shortcut for :meth:`Client.send_game` that sends to this message's
        chat and, outside private chats, replies to this message. Bots only.
        On a business message the reply goes through its business connection;
        in a channel's direct messages chat it goes to this message's topic.

        Args:
            game_short_name: The game's short name, as set up with @BotFather.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            reply_markup: An inline keyboard, a custom reply keyboard, or an
                instruction to remove the reply keyboard or force a reply.
            **kwargs: Other keyword arguments of :meth:`Client.send_game`, such as
                ``schedule_date`` or ``protect_content``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_game(
            **self._reply_args(quote, reply_to_message_id, kwargs),
            game_short_name=game_short_name,
            disable_notification=disable_notification,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def reply_invoice(
        self,
        title: str,
        description: str,
        payload: str | bytes,
        currency: str,
        prices: list[LabeledPrice],
        quote: bool | None = None,
        reply_to_message_id: int | None = None,
        **kwargs: Any,
    ) -> Message:
        """Reply to this message with an invoice.

        A shortcut for :meth:`Client.send_invoice` that sends to this message's
        chat and, outside private chats, replies to this message. Bots only. On a
        business message the reply goes through its business connection; in a
        channel's direct messages chat it goes to this message's topic. New in
        oxigram, past Pyrogram 2.0.106.

        Args:
            title: The product's name, 1 to 32 characters.
            description: The product's description, 1 to 255 characters.
            payload: Data of your own, 1 to 128 bytes, that the payment updates
                carry back to the bot; users never see it.
            currency: The three-letter ISO 4217 code of the currency, or ``"XTR"``
                for Telegram Stars.
            prices: The price, in portions such as the product, a tax or a
                discount. An invoice in Telegram Stars takes exactly one.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one. Can't be combined with ``reply_parameters``.
            **kwargs: Other keyword arguments of :meth:`Client.send_invoice`, such as
                ``provider_token`` or ``reply_markup``. Pass ``quote=False`` with
                ``reply_parameters``, which can't be combined with a reply to this
                message.

        Returns:
            The sent message.

        Raises:
            ValueError: When the message has no chat (it was built by hand).

        Example:
            ```python
            from oxigram.types import LabeledPrice

            await message.reply_invoice(
                "Premium plan",
                "A month of premium features",
                "plan-premium-1m",
                "XTR",
                [LabeledPrice("Premium plan", 50)],
            )
            ```
        """
        return await self.client.send_invoice(
            **self._reply_args(quote, reply_to_message_id, kwargs),
            title=title,
            description=description,
            payload=payload,
            currency=currency,
            prices=prices,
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
        """Download this message's media.

        A shortcut for :meth:`Client.download_media` with
        ``message`` filled in. It downloads the message's
        audio, document, photo, sticker, animation, video, voice note or video
        note, or the new photo of a chat photo service message.

        Args:
            file_name: Where to save the file. A path ending in a separator is a
                directory, and the file keeps its own name there (or gets a
                generated one). Relative paths start from the working directory.
                Left empty, the file goes into ``downloads/``.
            in_memory: Keep the file in memory and return it as a ``BytesIO``
                (named after the file), instead of writing it to disk.
            block: Wait for the download to finish. ``False`` runs it in the
                background and returns ``None`` at once.
            progress: A callback to follow the download, called as
                ``progress(current, total, *progress_args)`` with the bytes received
                so far and the file's size. It may be a coroutine function. Calling
                :meth:`Client.stop_transmission` in it cancels the download.
            progress_args: Extra arguments for ``progress``, passed after
                ``current`` and ``total``.

        Returns:
            The absolute path of the saved file; with ``in_memory``, the file as
            a ``BytesIO``. ``None`` when ``block`` is off or ``progress`` stopped
            the download.

        Raises:
            ValueError: When the message has no downloadable media.

        Example:
            ```python
            path = await message.download()

            # into a folder, keeping the file's name
            path = await message.download("media/")

            # in memory, without touching the disk
            buffer = await message.download(in_memory=True)
            data = buffer.getvalue()
            ```
        """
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
        """Edit this message's text.

        A shortcut for :meth:`Client.edit_message_text` with
        ``chat_id`` and ``message_id`` filled in. ``edit`` is an alias. On a business
        message it goes through the message's business connection.

        Args:
            text: The new text.
            parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
                (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
            entities: Formatting entities to send with ``text``, instead of
                parsing it. ``text`` is then sent verbatim.
            disable_web_page_preview: Send no link preview. Can't be combined
                with ``link_preview_options``.
            reply_markup: An inline keyboard for the edited message.
            link_preview_options: Which link to preview and how: its size, and
                whether it goes above the text. Can't be combined with
                ``disable_web_page_preview``.

        Returns:
            The edited message.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand), or when both ``disable_web_page_preview`` and
                ``link_preview_options`` are given.

        Example:
            ```python
            sent = await message.reply_text("Working on it...")
            await sent.edit_text("Done!")
            ```
        """
        return await self.client.edit_message_text(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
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

        A shortcut for :meth:`Client.edit_message_caption` with
        ``chat_id`` and ``message_id`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            caption: The new caption.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            reply_markup: An inline keyboard for the edited message.
            show_caption_above_media: Show the caption above the media instead
                of below it.

        Returns:
            The edited message.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.edit_message_caption(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            reply_markup=reply_markup,
            show_caption_above_media=show_caption_above_media,
        )

    async def edit_media(self, media: Any, reply_markup: ReplyMarkup | None = None) -> Message:
        """Replace this message's media with a new photo, video, animation, audio file or document.

        A shortcut for :meth:`Client.edit_message_media` with
        ``chat_id`` and ``message_id`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            media: The new media, as an :class:`~oxigram.types.InputMedia`
                descriptor such as :class:`~oxigram.types.InputMediaPhoto`. A
                caption of ``None`` keeps the old one and ``""`` clears it.
            reply_markup: An inline keyboard for the edited message.

        Returns:
            The edited message.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.edit_message_media(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
            media=media,
            reply_markup=reply_markup,
        )

    async def edit_reply_markup(self, reply_markup: ReplyMarkup | None = None) -> Message:
        """Edit this message's inline keyboard, leaving its text and media as they are.

        A shortcut for :meth:`Client.edit_message_reply_markup` with
        ``chat_id`` and ``message_id`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            reply_markup: The new inline keyboard. ``None``, the default, removes
                the keyboard.

        Returns:
            The edited message.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.edit_message_reply_markup(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
            reply_markup=reply_markup,
        )

    async def pin(
        self, disable_notification: bool = False, both_sides: bool = False
    ) -> Message | None:
        """Pin this message in its chat.

        A shortcut for :meth:`Client.pin_chat_message` with
        ``chat_id`` and ``message_id`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            disable_notification: Pin it silently, without notifying the chat's
                members.
            both_sides: In a private chat, pin it for the other party too.

        Returns:
            The service message announcing the pin, or ``None`` when Telegram
            sends none.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.pin_chat_message(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
            disable_notification=disable_notification,
            both_sides=both_sides,
        )

    async def unpin(self) -> bool:
        """Unpin this message.

        A shortcut for :meth:`Client.unpin_chat_message` with
        ``chat_id`` and ``message_id`` filled in. On a business
        message it goes through the message's business connection.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.unpin_chat_message(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            **self._business_args(),
        )

    async def delete(self, revoke: bool = True) -> int:
        """Delete this message.

        A shortcut for :meth:`Client.delete_messages` with
        ``chat_id`` and ``message_ids`` filled in. On a business
        message it goes through the message's business connection.

        Args:
            revoke: Delete it for everyone. ``False`` deletes it only for
                yourself, which works only in private chats and basic groups.

        Returns:
            How many messages were deleted.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).

        Example:
            ```python
            await message.delete()
            ```
        """
        return await self.client.delete_messages(
            chat_id=self._bound_chat_id(),
            message_ids=self._bound_message_id(),
            revoke=revoke,
            **self._business_args(),
        )

    async def forward(
        self,
        chat_id: int | str,
        disable_notification: bool | None = None,
        schedule_date: datetime | None = None,
    ) -> Message:
        """Forward this message to another chat.

        A shortcut for :meth:`Client.forward_messages` with
        ``from_chat_id`` and ``message_ids`` filled in. The forwarded
        message shows where it came from; :meth:`copy` sends one without that
        header.

        Args:
            chat_id: The chat to forward to: a numeric chat id, a username (with
                or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
                Messages.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            schedule_date: When to send the message, instead of now. Telegram
                holds it in the chat's scheduled messages until then.

        Returns:
            The forwarded message.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).

        Example:
            ```python
            await message.forward("me")
            ```
        """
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
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        direct_messages_topic_id: int | None = None,
        suggested_post_parameters: SuggestedPostParameters | None = None,
        message_effect_id: int | None = None,
        video_start_timestamp: int | None = None,
    ) -> Message | None:
        """Send a copy of this message to a chat, without the forward header.

        The copy is a new message with the same content. Text keeps its
        formatting and is sent with :meth:`Client.send_message`; media is
        re-sent by its ``file_id`` with :meth:`Client.send_cached_media`;
        contacts, venues, locations, polls and games are sent again from their
        details (a poll as a new poll with the same question and options).

        Service messages, empty messages and, for user accounts, games are
        not copied: a warning is logged and ``None`` returned, as in Pyrogram.
        Copies of contacts, venues, locations and polls ignore
        ``reply_to_message_id``, ``protect_content`` and ``reply_markup``, and
        copies of games take only ``disable_notification``.

        Args:
            chat_id: The chat to send to: a numeric chat id, a username (with
                or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
                Messages.
            caption: A new caption for a photo, audio file, document, video,
                animation or voice note. ``None``, the default, keeps the original
                caption and its formatting.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
                :meth:`Client.set_parse_mode` changed it.
            caption_entities: Formatting entities to send with ``caption``,
                instead of parsing it. ``caption`` is then sent verbatim.
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the target chat to reply
                to. Can't be combined with ``reply_parameters``.
            schedule_date: When to send the message, instead of now. Telegram
                holds it in the chat's scheduled messages until then.
            protect_content: Keep the message from being forwarded or saved.
            reply_markup: A keyboard for the copy: an inline keyboard, a custom
                reply keyboard, or an instruction to remove the reply keyboard or
                force a reply. Left out, the copy keeps the original's keyboard;
                ``None`` sends it without one.
            message_thread_id: The forum topic to send to, by the id of its first
                message.
            reply_parameters: What to reply to, when ``reply_to_message_id`` is not
                enough: a message in another chat, or a quote of part of it.
            allow_paid_broadcast: Pay to send the message past the broadcast limit of 30
                messages a second, 0.1 Telegram Stars a message from the bot's balance;
                bots only.
            paid_message_star_count: The Telegram Stars to pay for sending the message,
                in a chat that charges for messages
                (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts
                only.
            direct_messages_topic_id: The topic of a channel's direct messages chat to
                send to, by the id of the user it is with
                (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's
                admins must name one there.
            suggested_post_parameters: Send the message as a post suggested to the
                channel, on these terms; in a channel's direct messages chat only. Polls
                can't be suggested.
            message_effect_id: The id of a message effect (an animation played when the
                message is shown), in private chats only.
            video_start_timestamp: Where a copied video starts playing, in seconds from
                its beginning.

        Returns:
            The copy, or ``None`` when the message can't be copied (see above).

        Raises:
            ValueError: When the message holds nothing that can be copied.

        Example:
            ```python
            await message.copy("me")

            # with a new caption, as a reply in the target chat
            await message.copy(chat_id, caption="Look at this", reply_to_message_id=42)
            ```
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
        if allow_paid_broadcast:
            common["allow_paid_broadcast"] = allow_paid_broadcast
        if paid_message_star_count:
            common["paid_message_star_count"] = paid_message_star_count
        if direct_messages_topic_id:
            common["direct_messages_topic_id"] = direct_messages_topic_id
        if suggested_post_parameters is not None:
            common["suggested_post_parameters"] = suggested_post_parameters
        if message_effect_id:
            common["message_effect_id"] = message_effect_id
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
                if kind == "video" and video_start_timestamp is not None:
                    # a new start needs the video sender
                    return await client.send_video(
                        chat_id,
                        item.file_id,
                        caption=caption,
                        parse_mode=parse_mode,
                        caption_entities=caption_entities,
                        start_timestamp=video_start_timestamp,
                        **sent,
                    )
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
            # polls can't be suggested posts
            common.pop("suggested_post_parameters", None)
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

        A reply-keyboard button sends its text to the chat with
        :meth:`reply_text`. A callback button asks the bot for its answer
        through :meth:`Client.request_callback_answer` (user accounts only).
        URL and switch-inline buttons are not followed: their URL or query is
        returned.

        Args:
            x: Which button. With ``y`` left out, an ``int`` counts the buttons
                row by row from ``0`` (negative values count from the end), and a
                ``str`` picks the first button with that label. With ``y``, the
                button's column in its row, from ``0``.
            y: The button's row, from ``0``, to pick a button by column and row.
            quote: For a reply-keyboard button, whether the text it sends
                replies to this message, as in :meth:`reply_text`.
            timeout: How many seconds to wait for the bot to answer a callback
                button.

        Returns:
            What pressing the button gives: for a reply-keyboard button, the
            message it sent; for a callback button, the bot's answer as
            Telegram's raw ``BotCallbackAnswer`` object (as in Pyrogram); for a
            URL button, the URL; for a switch-inline button, its query.

        Raises:
            ValueError: When the message has no keyboard, the button doesn't
                exist, the arguments don't pick a button in one of the ways above,
                or the button is of a kind this method doesn't support.
            TimeoutError: When the bot doesn't answer a callback button within
                ``timeout`` seconds.

        Example:
            ```python
            # the first button
            await message.click(0)

            # the button labeled "Yes"
            await message.click("Yes")

            # column 1 of row 0
            answer = await message.click(1, 0)
            ```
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
        """Reply to this message with a result of a bot's inline query.

        A shortcut for :meth:`Client.send_inline_bot_result` that sends to this message's
        chat and, outside private chats, replies to this message. User accounts only.

        Args:
            query_id: The id of the inline query's results, from
                :meth:`Client.get_inline_bot_results`.
            result_id: The id of the result to send.
            quote: Reply to this message. ``None``, the default, replies to it
                everywhere except in private chats; ``False`` sends a plain message to
                the chat. Ignored when ``reply_to_message_id`` is given. In a forum
                topic the message goes to this message's topic either way (under the
                ``pyrogram`` and ``hydrogram`` shims, as in Pyrogram 2.0.106, a message
                that doesn't reply goes to the General topic instead).
            disable_notification: Deliver the message silently: recipients get a
                notification with no sound.
            reply_to_message_id: The id of a message in the same chat to reply
                to, instead of this one.

        Returns:
            Telegram's raw reply (an ``Updates`` object), as in Pyrogram.

        Raises:
            ValueError: When the message has no chat (it was built by hand).
        """
        return await self.client.send_inline_bot_result(
            disable_notification=disable_notification,
            query_id=query_id,
            result_id=result_id,
            **self._reply_args(quote, reply_to_message_id),
        )

    async def get_media_group(self) -> list[Message]:
        """Get the messages of the album this message belongs to.

        A shortcut for :meth:`Client.get_media_group` with
        ``chat_id`` and ``message_id`` filled in.

        Returns:
            The album's messages, in order.

        Raises:
            ValueError: When the message isn't part of an album, or has no
                chat or id.
        """
        return await self.client.get_media_group(self._bound_chat_id(), self._bound_message_id())

    async def vote(self, option: int) -> Poll:
        """Vote in this message's poll.

        A shortcut for :meth:`Client.vote_poll` with
        ``chat_id`` and ``message_id`` filled in.

        Args:
            option: The 0-based index of the option to vote for.

        Returns:
            The poll, updated with the vote.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.vote_poll(self._bound_chat_id(), self._bound_message_id(), option)

    async def retract_vote(self) -> Poll:
        """Take back your vote in this message's poll.

        A shortcut for :meth:`Client.retract_vote` with
        ``chat_id`` and ``message_id`` filled in.

        Returns:
            The poll, updated without the vote.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).
        """
        return await self.client.retract_vote(self._bound_chat_id(), self._bound_message_id())

    async def react(
        self,
        emoji: int | str | list[int | str] | None = "",
        big: bool = False,
        *,
        add_to_recent: bool = False,
    ) -> bool:
        """React to this message.

        A shortcut for :meth:`Client.send_reaction` with
        ``chat_id`` and ``message_id`` filled in.

        Args:
            emoji: The reaction: an emoji, a custom emoji id (``int``), or a list
                of them (Premium accounts and channels can set several at once).
                ``""``, the default, removes your reactions.
            big: Play a bigger, longer animation.
            add_to_recent: Add the reaction to your recently used ones.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When the message has no chat or id (it was built by
                hand).

        Example:
            ```python
            await message.react("👍")

            # remove your reaction
            await message.react()
            ```
        """
        return await self.client.send_reaction(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            emoji=emoji,
            big=big,
            add_to_recent=add_to_recent,
        )

    @property
    def link(self) -> str:
        """The message's ``https://t.me/`` link.

        By username for a public group, supergroup or channel; otherwise the
        private ``t.me/c/`` form, which only opens for members of a supergroup or
        channel.
        """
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
        """Return this message as a Bot API-style dict.

        An oxigram helper: keys follow the Bot API (``message_id``, ``from``),
        nested objects become dicts and ``date`` is a Unix timestamp. Only the
        main attributes are included. ``str(message)`` gives Pyrogram's own JSON
        dump instead.

        Returns:
            The message as a dict.
        """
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
