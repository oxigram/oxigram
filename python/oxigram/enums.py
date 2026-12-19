"""Pyrogram-compatible enumerations (same names and string values)."""

from __future__ import annotations

from enum import Enum, auto


class AutoName(str, Enum):
    """String enum whose value is the lowercased member name."""

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return name.lower()

    def __repr__(self):
        return f"{type(self).__name__}.{self.name}"


class ParseMode(AutoName):
    """Parse modes for text and captions (see `oxigram.parser`).

    ``DEFAULT`` accepts Markdown and HTML together, ``MARKDOWN`` Markdown only,
    ``HTML`` HTML only; ``DISABLED`` sends the text as is.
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
    """Kinds of message media (``Message.media``)."""

    AUDIO = auto()
    DOCUMENT = auto()
    PHOTO = auto()
    STICKER = auto()
    VIDEO = auto()
    ANIMATION = auto()
    VOICE = auto()
    VIDEO_NOTE = auto()
    CONTACT = auto()
    LOCATION = auto()
    VENUE = auto()
    POLL = auto()
    WEB_PAGE = auto()
    DICE = auto()
    GAME = auto()


class PollType(AutoName):
    """Kinds of poll (``Poll.type``)."""

    QUIZ = auto()
    REGULAR = auto()


class ChatAction(AutoName):
    """Actions for :meth:`Client.send_chat_action`; the native core maps each
    value onto a wire ``SendMessageAction`` constructor."""

    TYPING = auto()
    UPLOAD_PHOTO = auto()
    RECORD_VIDEO = auto()
    UPLOAD_VIDEO = auto()
    RECORD_AUDIO = auto()
    UPLOAD_AUDIO = auto()
    UPLOAD_DOCUMENT = auto()
    FIND_LOCATION = auto()
    RECORD_VIDEO_NOTE = auto()
    UPLOAD_VIDEO_NOTE = auto()
    PLAYING = auto()
    CHOOSE_CONTACT = auto()
    SPEAKING = auto()
    IMPORT_HISTORY = auto()
    CHOOSE_STICKER = auto()
    CANCEL = auto()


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
