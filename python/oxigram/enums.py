"""Pyrogram-compatible enumerations (same names and string values)."""

from __future__ import annotations

from enum import Enum, auto


class AutoName(str, Enum):
    """String enum whose value is the lowercased member name, like Pyrogram's."""

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return name.lower()

    def __repr__(self):
        return f"{type(self).__name__}.{self.name}"


class ParseMode(AutoName):
    """Parse modes for text messages.

    ``DEFAULT`` and ``MARKDOWN`` both map to grammers' markdown builder;
    ``HTML`` maps to grammers' HTML builder; ``DISABLED`` sends plain text.
    """

    DEFAULT = auto()
    MARKDOWN = auto()
    HTML = auto()
    DISABLED = auto()


class ChatType(AutoName):
    PRIVATE = auto()
    BOT = auto()
    GROUP = auto()
    SUPERGROUP = auto()
    CHANNEL = auto()


class ChatMemberStatus(AutoName):
    """The member's status in a chat."""

    OWNER = auto()
    ADMINISTRATOR = auto()
    MEMBER = auto()
    RESTRICTED = auto()
    LEFT = auto()
    BANNED = auto()


class ChatMembersFilter(AutoName):
    """Filter values for ``Client.get_chat_members``."""

    SEARCH = "search"
    BANNED = "banned"
    RESTRICTED = "restricted"
    BOTS = "bots"
    RECENT = "recent"
    ADMINISTRATORS = "administrators"


class MessageServiceType(AutoName):
    """Kinds of service message (``Message.service``)."""

    NEW_CHAT_MEMBERS = auto()
    LEFT_CHAT_MEMBERS = auto()
    NEW_CHAT_TITLE = auto()
    NEW_CHAT_PHOTO = auto()
    DELETE_CHAT_PHOTO = auto()
    GROUP_CHAT_CREATED = auto()
    CHANNEL_CHAT_CREATED = auto()
    MIGRATE_TO_CHAT_ID = auto()
    MIGRATE_FROM_CHAT_ID = auto()
    PINNED_MESSAGE = auto()
    GAME_HIGH_SCORE = auto()
    VIDEO_CHAT_STARTED = auto()
    VIDEO_CHAT_ENDED = auto()
    VIDEO_CHAT_SCHEDULED = auto()
    VIDEO_CHAT_MEMBERS_INVITED = auto()
    WEB_APP_DATA = auto()


class MessageMediaType(AutoName):
    """Message media type enumeration used in ``Message``."""

    AUDIO = auto()
    "Audio media"

    DOCUMENT = auto()
    "Document media"

    PHOTO = auto()
    "Photo media"

    STICKER = auto()
    "Sticker media"

    VIDEO = auto()
    "Video media"

    ANIMATION = auto()
    "Animation media"

    VOICE = auto()
    "Voice media"

    VIDEO_NOTE = auto()
    "Video note media"

    CONTACT = auto()
    "Contact media"

    LOCATION = auto()
    "Location media"

    VENUE = auto()
    "Venue media"

    POLL = auto()
    "Poll media"

    WEB_PAGE = auto()
    "Web page media"

    DICE = auto()
    "Dice media"

    GAME = auto()
    "Game media"


class PollType(AutoName):
    """Poll type enumeration used in :obj:`~oxigram.types.Poll`."""

    QUIZ = auto()
    "Quiz poll"

    REGULAR = auto()
    "Regular poll"


class ChatAction(AutoName):
    """Chat action enumeration used in :meth:`Client.send_chat_action`.

    The values are the lowercase member names — the string the native core
    maps onto the wire's ``SendMessageAction`` constructors.
    """

    TYPING = auto()
    "Typing text message"

    UPLOAD_PHOTO = auto()
    "Uploading photo"

    RECORD_VIDEO = auto()
    "Recording video"

    UPLOAD_VIDEO = auto()
    "Uploading video"

    RECORD_AUDIO = auto()
    "Recording audio"

    UPLOAD_AUDIO = auto()
    "Uploading audio"

    UPLOAD_DOCUMENT = auto()
    "Uploading document"

    FIND_LOCATION = auto()
    "Finding location"

    RECORD_VIDEO_NOTE = auto()
    "Recording video note"

    UPLOAD_VIDEO_NOTE = auto()
    "Uploading video note"

    PLAYING = auto()
    "Playing game"

    CHOOSE_CONTACT = auto()
    "Choosing contact"

    SPEAKING = auto()
    "Speaking in group call"

    IMPORT_HISTORY = auto()
    "Importing history"

    CHOOSE_STICKER = auto()
    "Choosing sticker"

    CANCEL = auto()
    "Cancel ongoing chat action"


class SentCodeType(AutoName):
    """How the login code was delivered (``SentCode.type``)."""

    APP = auto()
    SMS = auto()
    CALL = auto()
    FLASH_CALL = auto()
    MISSED_CALL = auto()
    EMAIL_CODE = auto()
    EMAIL_SETUP_REQUIRED = auto()
    FRAGMENT_SMS = auto()
    FIREBASE_SMS = auto()
    SMS_WORD = auto()
    SMS_PHRASE = auto()


class MessageEntityType(AutoName):
    """Kinds of `message entity <https://core.telegram.org/bots/api#messageentity>`_."""

    MENTION = auto()
    HASHTAG = auto()
    CASHTAG = auto()
    BOT_COMMAND = auto()
    URL = auto()
    EMAIL = auto()
    PHONE_NUMBER = auto()
    BOLD = auto()
    ITALIC = auto()
    UNDERLINE = auto()
    STRIKETHROUGH = auto()
    SPOILER = auto()
    CODE = auto()
    PRE = auto()
    TEXT_LINK = auto()
    TEXT_MENTION = auto()
    BLOCKQUOTE = auto()
    CUSTOM_EMOJI = auto()
    BANK_CARD = auto()
    UNKNOWN = auto()


__all__ = [
    "AutoName",
    "ChatAction",
    "ChatMemberStatus",
    "ChatMembersFilter",
    "ChatType",
    "MessageEntityType",
    "MessageMediaType",
    "MessageServiceType",
    "ParseMode",
    "PollType",
    "SentCodeType",
]
