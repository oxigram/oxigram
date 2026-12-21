"""Pyrogram-compatible enumerations (same names and string values)."""

from __future__ import annotations

from enum import Enum, auto


# Not StrEnum: it changes str() and format() of members, which Pyrogram code sees.
class AutoName(str, Enum):  # noqa: UP042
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
    """Markdown and HTML together, as Pyrogram's default mode."""
    MARKDOWN = auto()
    """Markdown only."""
    HTML = auto()
    """HTML only."""
    DISABLED = auto()
    """No parsing: the text is sent as is. The string ``"none"`` is accepted for it too."""


class ChatType(AutoName):
    """The kind of a chat (``Chat.type``)."""

    PRIVATE = auto()
    """A private chat with a user."""
    BOT = auto()
    """A private chat with a bot."""
    GROUP = auto()
    """A basic group."""
    SUPERGROUP = auto()
    """A supergroup."""
    CHANNEL = auto()
    """A broadcast channel."""


class ChatMemberStatus(AutoName):
    """A member's status in a chat (``ChatMember.status``)."""

    OWNER = auto()
    """The chat's creator."""
    ADMINISTRATOR = auto()
    """An administrator."""
    MEMBER = auto()
    """A member with no special rights or restrictions."""
    RESTRICTED = auto()
    """A member with restricted permissions."""
    LEFT = auto()
    """Not in the chat (for example, left it)."""
    BANNED = auto()
    """Banned from the chat."""


class ChatMembersFilter(AutoName):
    """Which members :meth:`~oxigram.Client.get_chat_members` lists."""

    SEARCH = "search"
    """Members matching a search query."""
    BANNED = "banned"
    """Banned members."""
    RESTRICTED = "restricted"
    """Members with restricted permissions."""
    BOTS = "bots"
    """Bots."""
    RECENT = "recent"
    """Recent members, as Telegram lists them by default."""
    ADMINISTRATORS = "administrators"
    """The owner and administrators."""


class MessageServiceType(AutoName):
    """The kind of a service message (``Message.service``)."""

    NEW_CHAT_MEMBERS = auto()
    """Users joined or were added to the chat (``Message.new_chat_members``)."""
    LEFT_CHAT_MEMBERS = auto()
    """A user left or was removed from the chat (``Message.left_chat_member``)."""
    NEW_CHAT_TITLE = auto()
    """The chat's title changed (``Message.new_chat_title``)."""
    NEW_CHAT_PHOTO = auto()
    """The chat's photo changed (``Message.new_chat_photo``)."""
    DELETE_CHAT_PHOTO = auto()
    """The chat's photo was removed."""
    GROUP_CHAT_CREATED = auto()
    """A basic group was created."""
    CHANNEL_CHAT_CREATED = auto()
    """A channel or supergroup was created."""
    MIGRATE_TO_CHAT_ID = auto()
    """A basic group was upgraded to a supergroup (``Message.migrate_to_chat_id``)."""
    MIGRATE_FROM_CHAT_ID = auto()
    """This supergroup was upgraded from a basic group (``Message.migrate_from_chat_id``)."""
    PINNED_MESSAGE = auto()
    """A message was pinned (``Message.pinned_message``)."""
    GAME_HIGH_SCORE = auto()
    """A user set a high score in a game (``Message.game_high_score``)."""
    VIDEO_CHAT_STARTED = auto()
    """A video chat started (``Message.video_chat_started``)."""
    VIDEO_CHAT_ENDED = auto()
    """A video chat ended (``Message.video_chat_ended``)."""
    VIDEO_CHAT_SCHEDULED = auto()
    """A video chat was scheduled (``Message.video_chat_scheduled``)."""
    VIDEO_CHAT_MEMBERS_INVITED = auto()
    """Users were invited to a video chat (``Message.video_chat_members_invited``)."""
    WEB_APP_DATA = auto()
    """A Web App sent data to the bot (``Message.web_app_data``)."""
    # Not in Pyrogram 2.0.106: a shim client never sees these (see `_compat`).
    FORUM_TOPIC_CREATED = auto()
    """A forum topic was created (``Message.forum_topic_created``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    FORUM_TOPIC_EDITED = auto()
    """A forum topic's name or icon changed (``Message.forum_topic_edited``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    FORUM_TOPIC_CLOSED = auto()
    """A forum topic was closed. New in oxigram: the ``pyrogram`` and ``hydrogram`` shims
    never produce it.
    """
    FORUM_TOPIC_REOPENED = auto()
    """A forum topic was reopened. New in oxigram: the ``pyrogram`` and ``hydrogram`` shims
    never produce it.
    """
    GENERAL_FORUM_TOPIC_HIDDEN = auto()
    """The forum's General topic was hidden. New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    GENERAL_FORUM_TOPIC_UNHIDDEN = auto()
    """The forum's General topic was unhidden. New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    USERS_SHARED = auto()
    """The user shared users with the bot through a keyboard button
    (``Message.users_shared``). New in oxigram: the ``pyrogram`` and ``hydrogram`` shims
    never produce it.
    """
    CHAT_SHARED = auto()
    """The user shared a chat with the bot through a keyboard button
    (``Message.chat_shared``). New in oxigram: the ``pyrogram`` and ``hydrogram`` shims
    never produce it.
    """
    GIVEAWAY_CREATED = auto()
    """A giveaway was scheduled (``Message.giveaway_created``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    GIVEAWAY_COMPLETED = auto()
    """A giveaway without public winners ended (``Message.giveaway_completed``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    BOOST_ADDED = auto()
    """A user boosted the chat (``Message.boost_added``). New in oxigram: the ``pyrogram``
    and ``hydrogram`` shims never produce it.
    """
    SUCCESSFUL_PAYMENT = auto()
    """A payment went through (``Message.successful_payment``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    REFUNDED_PAYMENT = auto()
    """A payment was refunded (``Message.refunded_payment``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    GIFT = auto()
    """A regular gift was sent or received (``Message.gift``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    UNIQUE_GIFT = auto()
    """A unique gift was sent or received (``Message.unique_gift``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    GIFT_UPGRADE_SENT = auto()
    """An upgrade was paid for a gift sent earlier (``Message.gift_upgrade_sent``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    CHECKLIST_TASKS_DONE = auto()
    """Tasks of a checklist were marked as done or not done
    (``Message.checklist_tasks_done``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    CHECKLIST_TASKS_ADDED = auto()
    """Tasks were added to a checklist (``Message.checklist_tasks_added``). New in oxigram:
    the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    POLL_OPTION_ADDED = auto()
    """An option was added to a poll (``Message.poll_option_added``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    POLL_OPTION_DELETED = auto()
    """An option was deleted from a poll (``Message.poll_option_deleted``). New in oxigram:
    the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    CHAT_BACKGROUND_SET = auto()
    """A background was set in the chat (``Message.chat_background_set``). New in oxigram:
    the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    WRITE_ACCESS_ALLOWED = auto()
    """A user allowed the bot to write to them (``Message.write_access_allowed``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    PROXIMITY_ALERT_TRIGGERED = auto()
    """A user sharing their live location came within another user's proximity alert
    distance (``Message.proximity_alert_triggered``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    MESSAGE_AUTO_DELETE_TIMER_CHANGED = auto()
    """The chat's auto-delete timer changed (``Message.message_auto_delete_timer_changed``).
    New in oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    CHAT_OWNER_LEFT = auto()
    """The chat's owner left it (``Message.chat_owner_left``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    CHAT_OWNER_CHANGED = auto()
    """The chat's ownership passed to another user (``Message.chat_owner_changed``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    PAID_MESSAGE_PRICE_CHANGED = auto()
    """The price of messages in the supergroup changed
    (``Message.paid_message_price_changed``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    DIRECT_MESSAGE_PRICE_CHANGED = auto()
    """The price of direct messages to the channel changed
    (``Message.direct_message_price_changed``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    PAID_MESSAGES_WAIVED = auto()
    """The sender used the other user's link to send messages without paying Telegram Stars
    (``Message.paid_messages_waived``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    SUGGESTED_POST_APPROVED = auto()
    """A suggested post was approved (``Message.suggested_post_approved``). New in oxigram:
    the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    SUGGESTED_POST_APPROVAL_FAILED = auto()
    """A suggested post's approval failed (``Message.suggested_post_approval_failed``). New
    in oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    SUGGESTED_POST_DECLINED = auto()
    """A suggested post was declined (``Message.suggested_post_declined``). New in oxigram:
    the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    SUGGESTED_POST_PAID = auto()
    """A payment for a suggested post was received (``Message.suggested_post_paid``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    SUGGESTED_POST_REFUNDED = auto()
    """A payment for a suggested post was refunded (``Message.suggested_post_refunded``).
    New in oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    MANAGED_BOT_CREATED = auto()
    """A bot was created to be managed by the current bot (``Message.managed_bot_created``).
    New in oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    COMMUNITY_CHAT_ADDED = auto()
    """The chat or bot was added to a community (``Message.community_chat_added``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    COMMUNITY_CHAT_REMOVED = auto()
    """The chat or bot was removed from a community (``Message.community_chat_removed``).
    New in oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    COMMUNITY_CHAT_JOINED = auto()
    """A user joined the chat from a community (``Message.community_chat_joined``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    TON_WALLET_TRANSFER = auto()
    """A transfer with a TON wallet (``Message.ton_wallet_transfer``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    PASSPORT_DATA = auto()
    """Telegram Passport data a user shared with the bot (``Message.passport_data``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """


class MessageMediaType(AutoName):
    """The kind of media a message carries (``Message.media``)."""

    AUDIO = auto()
    """An audio file (``Message.audio``)."""
    DOCUMENT = auto()
    """A general file (``Message.document``)."""
    PHOTO = auto()
    """A photo (``Message.photo``)."""
    STICKER = auto()
    """A sticker (``Message.sticker``)."""
    VIDEO = auto()
    """A video (``Message.video``)."""
    ANIMATION = auto()
    """An animation: a GIF or a silent video (``Message.animation``)."""
    VOICE = auto()
    """A voice note (``Message.voice``)."""
    VIDEO_NOTE = auto()
    """A round video note (``Message.video_note``)."""
    CONTACT = auto()
    """A shared contact (``Message.contact``)."""
    LOCATION = auto()
    """A location (``Message.location``). Live locations are left unparsed."""
    VENUE = auto()
    """A venue (``Message.venue``)."""
    POLL = auto()
    """A poll (``Message.poll``)."""
    WEB_PAGE = auto()
    """A link preview (``Message.web_page``)."""
    DICE = auto()
    """A dice or other animated emoji with a random value (``Message.dice``)."""
    GAME = auto()
    """A game (``Message.game``)."""
    # Not in Pyrogram 2.0.106: a shim client never sees these (see `_compat`).
    STORY = auto()
    """A story shared in the chat (``Message.story``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    GIVEAWAY = auto()
    """A scheduled giveaway (``Message.giveaway``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    GIVEAWAY_WINNERS = auto()
    """The results of a giveaway with public winners (``Message.giveaway_winners``). New in
    oxigram: the ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    INVOICE = auto()
    """An invoice for a payment (``Message.invoice``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    PAID_MEDIA = auto()
    """Media to be paid for in Telegram Stars (``Message.paid_media``). New in oxigram: the
    ``pyrogram`` and ``hydrogram`` shims never produce it.
    """
    CHECKLIST = auto()
    """A checklist (``Message.checklist``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """
    LIVE_PHOTO = auto()
    """A live photo: a photo with a short video (``Message.live_photo``, its still also in
    ``Message.photo``). Under the shims a live photo is a :attr:`PHOTO`.
    """
    WIDGET = auto()
    """An HTML widget a bot sent (``Message.widget``). New in oxigram: the ``pyrogram`` and
    ``hydrogram`` shims never produce it.
    """


class StoryPrivacy(AutoName):
    """Who may see a story. New in oxigram (not in Pyrogram 2.0.106)."""

    PUBLIC = auto()
    """Everyone."""
    CONTACTS = auto()
    """Your contacts."""
    CLOSE_FRIENDS = auto()
    """Your close friends."""
    SELECTED_USERS = auto()
    """Only the users you list (``allowed_users``, which is then required)."""


class MessageOriginType(AutoName):
    """Where a message came from (``MessageOrigin.type``). New in oxigram (not in Pyrogram
    2.0.106)."""

    USER = auto()
    """Sent by a user who allows linking to their account
    (:class:`~oxigram.types.MessageOriginUser`)."""
    HIDDEN_USER = auto()
    """Sent by a user who hides their account in forwards
    (:class:`~oxigram.types.MessageOriginHiddenUser`)."""
    CHAT = auto()
    """Sent on behalf of a group by an anonymous admin
    (:class:`~oxigram.types.MessageOriginChat`)."""
    CHANNEL = auto()
    """Posted in a channel (:class:`~oxigram.types.MessageOriginChannel`)."""


class PollType(AutoName):
    """The kind of a poll (``Poll.type``)."""

    QUIZ = auto()
    """A quiz, with one correct answer."""
    REGULAR = auto()
    """A regular poll."""


class ChatAction(AutoName):
    """What :meth:`~oxigram.Client.send_chat_action` shows the chat you're doing."""

    TYPING = auto()
    """Typing a text message."""
    UPLOAD_PHOTO = auto()
    """Sending a photo."""
    RECORD_VIDEO = auto()
    """Recording a video."""
    UPLOAD_VIDEO = auto()
    """Sending a video."""
    RECORD_AUDIO = auto()
    """Recording a voice note."""
    UPLOAD_AUDIO = auto()
    """Sending a voice note or audio file."""
    UPLOAD_DOCUMENT = auto()
    """Sending a file."""
    FIND_LOCATION = auto()
    """Picking a location to share."""
    RECORD_VIDEO_NOTE = auto()
    """Recording a round video note."""
    UPLOAD_VIDEO_NOTE = auto()
    """Sending a round video note."""
    PLAYING = auto()
    """Playing a game."""
    CHOOSE_CONTACT = auto()
    """Picking a contact to share."""
    SPEAKING = auto()
    """Speaking in a voice or video chat."""
    IMPORT_HISTORY = auto()
    """Importing message history."""
    CHOOSE_STICKER = auto()
    """Picking a sticker."""
    CANCEL = auto()
    """Stop showing the current action."""


class SentCodeType(AutoName):
    """How the login code was delivered (``SentCode.type``)."""

    APP = auto()
    """As a message in an official Telegram app on another of your devices."""
    SMS = auto()
    """By SMS."""
    CALL = auto()
    """In a phone call that reads it out."""
    FLASH_CALL = auto()
    """In a flash call: the code is the caller's number."""
    MISSED_CALL = auto()
    """In a missed call: the code is the last digits of the caller's number."""
    EMAIL_CODE = auto()
    """By email."""
    EMAIL_SETUP_REQUIRED = auto()
    """Not sent yet: the account must set up a login email first."""
    FRAGMENT_SMS = auto()
    """By SMS to an anonymous number bought on Fragment."""
    FIREBASE_SMS = auto()
    """By SMS, sent through Firebase."""
    SMS_WORD = auto()
    """By SMS, as a word instead of digits."""
    SMS_PHRASE = auto()
    """By SMS, as a phrase instead of digits."""


class MessageEntityType(AutoName):
    """The kind of a formatting or detected entity in a text (``MessageEntity.type``)."""

    MENTION = auto()
    """An ``@username`` mention."""
    HASHTAG = auto()
    """A ``#hashtag``."""
    CASHTAG = auto()
    """A ``$CASHTAG``."""
    BOT_COMMAND = auto()
    """A ``/command``."""
    URL = auto()
    """A URL written in the text."""
    EMAIL = auto()
    """An email address."""
    PHONE_NUMBER = auto()
    """A phone number."""
    BOLD = auto()
    """Bold text."""
    ITALIC = auto()
    """Italic text."""
    UNDERLINE = auto()
    """Underlined text."""
    STRIKETHROUGH = auto()
    """Strikethrough text."""
    SPOILER = auto()
    """Spoiler text, hidden until tapped."""
    CODE = auto()
    """Inline monospace code."""
    PRE = auto()
    """A preformatted code block, optionally with a ``language``."""
    TEXT_LINK = auto()
    """Text linking to a ``url``."""
    TEXT_MENTION = auto()
    """A mention of a ``user`` without a username, by name."""
    BLOCKQUOTE = auto()
    """A block quote. A shim client also gets it for expandable block quotes."""
    CUSTOM_EMOJI = auto()
    """A custom emoji, by ``custom_emoji_id``."""
    BANK_CARD = auto()
    """A bank card number."""
    UNKNOWN = auto()
    """An entity Telegram marks as unknown."""
    # Not in Pyrogram 2.0.106: a shim client never sees these (see `_compat`).
    EXPANDABLE_BLOCKQUOTE = auto()
    """A block quote shown collapsed until expanded.

    New in oxigram: a shim client gets
    :attr:`~oxigram.enums.MessageEntityType.BLOCKQUOTE` instead.
    """
    DATE_TIME = auto()
    """A formatted date and time.

    New in oxigram: a shim client gets no entity, and the text stays plain.
    """
    TON_ADDRESS = auto()
    """An address in the TON blockchain.

    New in oxigram: a shim client gets no entity, and the text stays plain.
    """


class MessagesFilter(AutoName):
    """Which kind of message :meth:`~oxigram.Client.search_messages` finds."""

    EMPTY = auto()
    """Every kind of message."""
    PHOTO = auto()
    """Photos."""
    VIDEO = auto()
    """Videos."""
    PHOTO_VIDEO = auto()
    """Photos and videos."""
    DOCUMENT = auto()
    """Files."""
    URL = auto()
    """Messages with links."""
    ANIMATION = auto()
    """Animations (GIFs)."""
    VOICE_NOTE = auto()
    """Voice notes."""
    VIDEO_NOTE = auto()
    """Round video notes."""
    # An alias, as in Pyrogram: Telegram has one filter for round videos.
    AUDIO_VIDEO_NOTE = "video_note"
    """An alias of :attr:`~oxigram.enums.MessagesFilter.VIDEO_NOTE`, with the same value."""
    AUDIO = auto()
    """Audio files."""
    CHAT_PHOTO = auto()
    """Chat photo changes."""
    PHONE_CALL = auto()
    """Phone calls."""
    MENTION = auto()
    """Messages mentioning you."""
    LOCATION = auto()
    """Locations."""
    CONTACT = auto()
    """Shared contacts."""
    PINNED = auto()
    """Pinned messages."""


class NextCodeType(AutoName):
    """How the next login code will be delivered, if you ask to resend it
    (``SentCode.next_type``).
    """

    CALL = auto()
    """In a phone call that reads it out."""
    FLASH_CALL = auto()
    """In a flash call: the code is the caller's number."""
    MISSED_CALL = auto()
    """In a missed call: the code is the last digits of the caller's number."""
    SMS = auto()
    """By SMS."""
    FRAGMENT_SMS = auto()
    """By SMS to an anonymous number bought on Fragment."""


class UserStatus(AutoName):
    """A user's last-seen status (``User.status``)."""

    ONLINE = auto()
    """Online now (until ``User.next_offline_date``)."""
    OFFLINE = auto()
    """Offline, last seen at ``User.last_online_date``."""
    RECENTLY = auto()
    """Seen recently; the exact time is hidden."""
    LAST_WEEK = auto()
    """Seen within the last week; the exact time is hidden."""
    LAST_MONTH = auto()
    """Seen within the last month; the exact time is hidden."""
    LONG_AGO = auto()
    """Not seen for a long time, or never."""


class ChatEventAction(AutoName):
    """The kind of an event in a chat's admin log (``ChatEvent.action``)."""

    DESCRIPTION_CHANGED = auto()
    """The chat's description changed."""
    HISTORY_TTL_CHANGED = auto()
    """The auto-delete timer for new messages changed."""
    LINKED_CHAT_CHANGED = auto()
    """The linked discussion group or channel changed."""
    PHOTO_CHANGED = auto()
    """The chat's photo changed."""
    TITLE_CHANGED = auto()
    """The chat's title changed."""
    USERNAME_CHANGED = auto()
    """The chat's username changed."""
    CHAT_PERMISSIONS_CHANGED = auto()
    """The default permissions of members changed."""
    MESSAGE_DELETED = auto()
    """A message was deleted."""
    MESSAGE_EDITED = auto()
    """A message was edited."""
    INVITE_LINK_EDITED = auto()
    """An invite link was edited."""
    INVITE_LINK_REVOKED = auto()
    """An invite link was revoked."""
    INVITE_LINK_DELETED = auto()
    """An invite link was deleted."""
    MEMBER_INVITED = auto()
    """A member was added by another user."""
    MEMBER_JOINED = auto()
    """A user joined."""
    MEMBER_LEFT = auto()
    """A member left."""
    ADMINISTRATOR_PRIVILEGES_CHANGED = auto()
    """An administrator's rights changed, or a member was promoted or demoted."""
    MEMBER_PERMISSIONS_CHANGED = auto()
    """A member was restricted, banned or had restrictions lifted."""
    POLL_STOPPED = auto()
    """A poll was stopped."""
    INVITES_ENABLED = auto()
    """Members' permission to add users was turned on or off."""
    HISTORY_HIDDEN = auto()
    """Whether new members see earlier messages was toggled."""
    SIGNATURES_ENABLED = auto()
    """Author signatures on channel posts were turned on or off."""
    SLOW_MODE_CHANGED = auto()
    """The slow mode delay changed."""
    MESSAGE_PINNED = auto()
    """A message was pinned."""
    MESSAGE_UNPINNED = auto()
    """A message was unpinned."""
    UNKNOWN = auto()
    """An event oxigram has no kind for. Not produced as such: the event's ``action`` is
    then the string ``"ChatEventAction.UNKNOWN-types.<Name>"``, naming Telegram's raw
    action.
    """


class PrivacyKey(AutoName):
    """A privacy setting of a user account, as :meth:`~oxigram.Client.get_privacy` and
    :meth:`~oxigram.Client.set_privacy` take it. New in oxigram (not in Pyrogram 2.0.106)."""

    STATUS_TIMESTAMP = auto()
    """Who sees when you were last online."""
    CHAT_INVITE = auto()
    """Who may add you to groups and channels."""
    PHONE_CALL = auto()
    """Who may call you."""
    PHONE_P2P = auto()
    """Who may connect to you peer-to-peer in calls (others go through Telegram's servers)."""
    FORWARDS = auto()
    """Whose forwards of your messages link to your account."""
    PROFILE_PHOTO = auto()
    """Who sees your profile photos."""
    PHONE_NUMBER = auto()
    """Who sees your phone number."""
    ADDED_BY_PHONE = auto()
    """Who may find you by your phone number."""
    VOICE_MESSAGES = auto()
    """Who may send you voice and video notes."""
    ABOUT = auto()
    """Who sees your bio."""
    BIRTHDAY = auto()
    """Who sees your birthday."""
    STAR_GIFTS_AUTO_SAVE = auto()
    """Whose gifts are shown on your profile as soon as they arrive."""
    NO_PAID_MESSAGES = auto()
    """Who may message you for free when you charge for messages (see
    :meth:`~oxigram.Client.set_global_privacy_settings`)."""
    SAVED_MUSIC = auto()
    """Who sees the music saved on your profile."""


__all__ = [
    "AutoName",
    "ChatAction",
    "ChatEventAction",
    "ChatMemberStatus",
    "ChatMembersFilter",
    "ChatType",
    "MessageEntityType",
    "MessageMediaType",
    "MessageOriginType",
    "MessageServiceType",
    "MessagesFilter",
    "NextCodeType",
    "ParseMode",
    "PollType",
    "PrivacyKey",
    "SentCodeType",
    "StoryPrivacy",
    "UserStatus",
]
