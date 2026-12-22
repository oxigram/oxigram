"""Pyrogram-compatible filters (same algebra and semantics)."""

from __future__ import annotations

import re
from collections.abc import Callable
from functools import partial
from re import Pattern
from typing import TYPE_CHECKING, Any

from . import bridge, enums
from ._callables import is_async_callable
from .types import (
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineQuery,
    Message,
    ReplyKeyboardMarkup,
    Update,
)

if TYPE_CHECKING:
    from .client import Client


class Filter:
    """The base of every filter.

    A filter decides whether an update reaches a handler. Filters combine
    with ``&`` (both must pass), ``|`` (either passes) and ``~`` (negation);
    ``&`` and ``|`` stop early, as ``and`` and ``or`` do. To write your own,
    pass a function to :func:`create`, or subclass this and define
    ``async def __call__(self, client, update) -> bool``.

    Example:
        ```python
        from oxigram import filters

        @app.on_message(filters.text & ~filters.private)
        async def in_groups(client, message):
            ...
        ```
    """

    async def __call__(self, client: Client, update: Any) -> bool:
        raise NotImplementedError

    def __invert__(self) -> Filter:
        return InvertFilter(self)

    def __and__(self, other: Filter) -> Filter:
        return AndFilter(self, other)

    def __or__(self, other: Filter) -> Filter:
        return OrFilter(self, other)


class InvertFilter(Filter):
    """A filter that passes when ``base`` doesn't: what ``~base`` builds.

    Args:
        base: The filter to negate.
    """

    def __init__(self, base: Filter) -> None:
        self.base = base

    async def __call__(self, client: Client, update: Any) -> bool:
        return not await _await(self.base, client, update)


class AndFilter(Filter):
    """A filter that passes when both filters do: what ``base & other`` builds.

    ``other`` is only checked when ``base`` passes.

    Args:
        base: The first filter.
        other: The second filter.
    """

    def __init__(self, base: Filter, other: Filter) -> None:
        self.base = base
        self.other = other

    async def __call__(self, client: Client, update: Any) -> bool:
        if not await _await(self.base, client, update):
            return False
        return await _await(self.other, client, update)


class OrFilter(Filter):
    """A filter that passes when either filter does: what ``base | other`` builds.

    ``other`` is only checked when ``base`` fails.

    Args:
        base: The first filter.
        other: The second filter.
    """

    def __init__(self, base: Filter, other: Filter) -> None:
        self.base = base
        self.other = other

    async def __call__(self, client: Client, update: Any) -> bool:
        if await _await(self.base, client, update):
            return True
        return await _await(self.other, client, update)


async def _await(filter: Filter, client: Client, update: Any) -> bool:
    """Call a filter, supporting both coroutine and plain functions."""
    if is_async_callable(filter):
        return await filter(client, update)
    # custom filters built from plain functions run on the handler executor
    call: Any = partial(filter, client, update)
    return await client._require_loop().run_in_executor(client.executor, call)


CUSTOM_FILTER_NAME = "CustomFilter"
"""The class name :func:`create` gives a filter whose function has no name."""


def create(func: Callable[..., Any], name: str | None = None, **kwargs: Any) -> Filter:
    """Create a custom filter from a function.

    The function is called as ``func(flt, client, update)`` and returns
    whether the update passes: ``flt`` is the filter itself, so the keyword
    arguments given here can be read from it. It may be a coroutine function;
    a plain function runs in the client's thread pool.

    Args:
        func: The function deciding whether an update passes.
        name: The name of the filter's class; the function's name when left
            out.
        **kwargs: Attributes to set on the filter, for ``func`` to read
            from ``flt``.

    Returns:
        The new filter, ready to combine with others.

    Example:
        ```python
        from oxigram import filters


        async def contains(flt, client, message):
            return flt.word in (message.text or "")


        hello = filters.create(contains, word="hello")


        @app.on_message(hello & filters.private)
        async def greet(client, message):
            await message.reply_text("Hello to you too!")
        ```
    """
    return type(
        name or func.__name__ or CUSTOM_FILTER_NAME,
        (Filter,),
        {"__call__": func, **kwargs},
    )()


def _bool_filter(field: str) -> Filter:
    """A filter that matches when the given (possibly absent) field is truthy."""

    async def func(_, __, m: Message) -> bool:
        return bool(getattr(m, field, None))

    return create(func, f"{field}_filter")


# -- basic filters ----------------------------------------------------------


async def all_filter(_, __, ___: Any) -> bool:
    return True


all = create(all_filter)
"""Match every update."""


async def me_filter(_, __, m: Message) -> bool:
    return bool((m.from_user and m.from_user.is_self) or getattr(m, "outgoing", False))


me = create(me_filter)
"""Match messages you sent: from your own account, or outgoing."""


async def bot_filter(_, __, m: Message) -> bool:
    return bool(m.from_user and m.from_user.is_bot)


bot = create(bot_filter)
"""Match messages sent by a bot."""


async def incoming_filter(_, __, m: Message) -> bool:
    return not m.outgoing


incoming = create(incoming_filter)
"""Match incoming messages (not ``outgoing``)."""


async def outgoing_filter(_, __, m: Message) -> bool:
    return m.outgoing


outgoing = create(outgoing_filter)
"""Match outgoing messages: the ones your account sent."""


async def text_filter(_, __, m: Message) -> bool:
    return bool(m.text)


text = create(text_filter)
"""Match text messages (``Message.text`` set; media captions don't count)."""


async def reply_filter(_, __, m: Message) -> bool:
    return bool(m.reply_to_message_id)


reply = create(reply_filter)
"""Match messages that reply to another message."""


async def caption_filter(_, __, m: Message) -> bool:
    return bool(m.caption)


caption = create(caption_filter)
"""Match media messages with a caption."""


async def media_filter(_, __, m: Message) -> bool:
    return bool(m.media)


media = create(media_filter)
"""Match messages carrying any media (``Message.media`` set)."""


async def service_filter(_, __, m: Message) -> bool:
    return bool(m.service)


service = create(service_filter)
"""Match service messages (``Message.service`` set), such as a member joining."""


async def mentioned_filter(_, __, m: Message) -> bool:
    return bool(m.mentioned)


mentioned = create(mentioned_filter)
"""Match messages that mention you."""


async def via_bot_filter(_, __, m: Message) -> bool:
    return bool(m.via_bot)


via_bot = create(via_bot_filter)
"""Match messages sent through an inline bot (``Message.via_bot`` set)."""


async def forwarded_filter(_, __, m: Message) -> bool:
    return bool(m.forward_date)


forwarded = create(forwarded_filter)
"""Match forwarded messages."""


async def linked_channel_filter(_, __, m: Message) -> bool:
    return bool(m.forward_from_chat and not m.from_user)


linked_channel = create(linked_channel_filter)
"""Match messages forwarded from a channel that have no sender user, such as the
posts a channel forwards to its linked discussion group.
"""

# -- media filters ------------------------------------------------------------
audio = _bool_filter("audio")
"""Match messages with an audio file (``Message.audio``)."""
document = _bool_filter("document")
"""Match messages with a general file (``Message.document``)."""
photo = _bool_filter("photo")
"""Match messages with a photo (``Message.photo``)."""
sticker = _bool_filter("sticker")
"""Match messages with a sticker (``Message.sticker``)."""
video = _bool_filter("video")
"""Match messages with a video (``Message.video``)."""
animation = _bool_filter("animation")
"""Match messages with an animation (``Message.animation``)."""
game = _bool_filter("game")
"""Match messages with a game (``Message.game``)."""
voice = _bool_filter("voice")
"""Match messages with a voice note (``Message.voice``)."""
video_note = _bool_filter("video_note")
"""Match messages with a round video note (``Message.video_note``)."""
contact = _bool_filter("contact")
"""Match messages with a shared contact (``Message.contact``)."""
location = _bool_filter("location")
"""Match messages with a location (``Message.location``)."""
venue = _bool_filter("venue")
"""Match messages with a venue (``Message.venue``)."""
poll = _bool_filter("poll")
"""Match messages with a poll (``Message.poll``)."""
web_page = _bool_filter("web_page")
"""Match messages with a link preview (``Message.web_page``)."""
dice = _bool_filter("dice")
"""Match messages with a dice or other animated emoji (``Message.dice``)."""
media_group = _bool_filter("media_group_id")
"""Match messages that are part of an album (``Message.media_group_id`` set)."""
media_spoiler = _bool_filter("has_media_spoiler")
"""Match messages whose media is covered by a spoiler."""


async def reply_keyboard_filter(_, __, m: Message) -> bool:
    return isinstance(m.reply_markup, ReplyKeyboardMarkup)


reply_keyboard = create(reply_keyboard_filter)
"""Match messages carrying a custom reply keyboard."""


async def inline_keyboard_filter(_, __, m: Message) -> bool:
    return isinstance(m.reply_markup, InlineKeyboardMarkup)


inline_keyboard = create(inline_keyboard_filter)
"""Match messages carrying an inline keyboard."""

# -- service-message filters ---------------------------------------------------
# `supergroup_chat_created` never matches, as in Pyrogram (a supergroup's
# creation is `channel_chat_created`).
new_chat_members = _bool_filter("new_chat_members")
"""Match service messages for users joining or being added to the chat."""
left_chat_member = _bool_filter("left_chat_member")
"""Match service messages for a user leaving or being removed from the chat."""
new_chat_title = _bool_filter("new_chat_title")
"""Match service messages for a change of the chat's title."""
new_chat_photo = _bool_filter("new_chat_photo")
"""Match service messages for a change of the chat's photo."""
delete_chat_photo = _bool_filter("delete_chat_photo")
"""Match service messages for the chat's photo being removed."""
group_chat_created = _bool_filter("group_chat_created")
"""Match service messages for a basic group being created."""
supergroup_chat_created = _bool_filter("supergroup_chat_created")
"""Never matches: a supergroup's creation is reported as
``filters.channel_chat_created``. Kept for Pyrogram compatibility.
"""
channel_chat_created = _bool_filter("channel_chat_created")
"""Match service messages for a channel or supergroup being created."""
migrate_to_chat_id = _bool_filter("migrate_to_chat_id")
"""Match service messages for a basic group being upgraded to a supergroup."""
migrate_from_chat_id = _bool_filter("migrate_from_chat_id")
"""Match service messages that start a supergroup upgraded from a basic group."""
pinned_message = _bool_filter("pinned_message")
"""Match service messages for a message being pinned."""
game_high_score = _bool_filter("game_high_score")
"""Match service messages for a new high score in a game."""
video_chat_started = _bool_filter("video_chat_started")
"""Match service messages for a video chat starting."""
video_chat_ended = _bool_filter("video_chat_ended")
"""Match service messages for a video chat ending."""
video_chat_members_invited = _bool_filter("video_chat_members_invited")
"""Match service messages for users being invited to a video chat."""
# past Pyrogram 2.0.106 (not in the shims' filters)
forum_topic_created = _bool_filter("forum_topic_created")
"""Match service messages for a forum topic being created.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
forum_topic_edited = _bool_filter("forum_topic_edited")
"""Match service messages for a forum topic being renamed or getting a new icon.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
forum_topic_closed = _bool_filter("forum_topic_closed")
"""Match service messages for a forum topic being closed.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
forum_topic_reopened = _bool_filter("forum_topic_reopened")
"""Match service messages for a forum topic being reopened.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
general_forum_topic_hidden = _bool_filter("general_forum_topic_hidden")
"""Match service messages for the forum's General topic being hidden.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
general_forum_topic_unhidden = _bool_filter("general_forum_topic_unhidden")
"""Match service messages for the forum's General topic being unhidden.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
topic_message = _bool_filter("is_topic_message")
"""Match messages sent in a forum topic (``Message.is_topic_message``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
story = _bool_filter("story")
"""Match messages that share a story (``Message.story``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
users_shared = _bool_filter("users_shared")
"""Match service messages for a user sharing users with the bot through a
keyboard button.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
chat_shared = _bool_filter("chat_shared")
"""Match service messages for a user sharing a chat with the bot through a
keyboard button.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""
giveaway = _bool_filter("giveaway")
"""Match messages announcing a giveaway (``Message.giveaway``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

giveaway_winners = _bool_filter("giveaway_winners")
"""Match messages with the results of a giveaway with public winners
(``Message.giveaway_winners``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

giveaway_created = _bool_filter("giveaway_created")
"""Match service messages for a scheduled giveaway.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

giveaway_completed = _bool_filter("giveaway_completed")
"""Match service messages for a giveaway without public winners that ended.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

boost_added = _bool_filter("boost_added")
"""Match service messages for a user boosting the chat.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

invoice = _bool_filter("invoice")
"""Match messages with an invoice (``Message.invoice``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

paid_media = _bool_filter("paid_media")
"""Match messages with media to be paid for in Telegram Stars
(``Message.paid_media``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

successful_payment = _bool_filter("successful_payment")
"""Match service messages for a payment that went through.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

refunded_payment = _bool_filter("refunded_payment")
"""Match service messages for a payment that was refunded.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

gift = _bool_filter("gift")
"""Match service messages for a regular gift sent or received (``Message.gift``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

unique_gift = _bool_filter("unique_gift")
"""Match service messages for a unique gift sent or received
(``Message.unique_gift``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

gift_upgrade_sent = _bool_filter("gift_upgrade_sent")
"""Match service messages for an upgrade paid for a gift sent earlier
(``Message.gift_upgrade_sent``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

checklist = _bool_filter("checklist")
"""Match checklist messages (``Message.checklist``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

checklist_tasks_done = _bool_filter("checklist_tasks_done")
"""Match service messages for tasks of a checklist marked as done or not done.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

checklist_tasks_added = _bool_filter("checklist_tasks_added")
"""Match service messages for tasks added to a checklist.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

poll_option_added = _bool_filter("poll_option_added")
"""Match service messages for an option added to a poll.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

poll_option_deleted = _bool_filter("poll_option_deleted")
"""Match service messages for an option deleted from a poll.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

chat_background_set = _bool_filter("chat_background_set")
"""Match service messages for a background set in the chat.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

write_access_allowed = _bool_filter("write_access_allowed")
"""Match service messages for a user allowing the bot to write to them.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

proximity_alert_triggered = _bool_filter("proximity_alert_triggered")
"""Match service messages for a triggered proximity alert.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

message_auto_delete_timer_changed = _bool_filter("message_auto_delete_timer_changed")
"""Match service messages for a change of the chat's auto-delete timer.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

chat_owner_left = _bool_filter("chat_owner_left")
"""Match service messages for the chat's owner leaving it.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

chat_owner_changed = _bool_filter("chat_owner_changed")
"""Match service messages for the chat's ownership passing to another user.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

paid_message_price_changed = _bool_filter("paid_message_price_changed")
"""Match service messages for a change in the price of messages in a supergroup.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

direct_message_price_changed = _bool_filter("direct_message_price_changed")
"""Match service messages for a change in the price of direct messages to a
channel.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

paid_messages_waived = _bool_filter("paid_messages_waived")
"""Match service messages for the sender messaging for free through the other
user's link.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_info = _bool_filter("suggested_post_info")
"""Match suggested posts (``Message.suggested_post_info``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_approved = _bool_filter("suggested_post_approved")
"""Match service messages for a suggested post approved.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_approval_failed = _bool_filter("suggested_post_approval_failed")
"""Match service messages for a suggested post whose approval failed.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_declined = _bool_filter("suggested_post_declined")
"""Match service messages for a suggested post declined.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_paid = _bool_filter("suggested_post_paid")
"""Match service messages for a payment received for a suggested post.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

suggested_post_refunded = _bool_filter("suggested_post_refunded")
"""Match service messages for a payment for a suggested post refunded.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

direct_messages_topic = _bool_filter("direct_messages_topic")
"""Match messages in a topic of a channel's direct messages chat
(``Message.direct_messages_topic``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

managed_bot_created = _bool_filter("managed_bot_created")
"""Match service messages for a bot created to be managed by the current bot.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

community_chat_added = _bool_filter("community_chat_added")
"""Match service messages for the chat or bot added to a community.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

community_chat_removed = _bool_filter("community_chat_removed")
"""Match service messages for the chat or bot removed from a community.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

community_chat_joined = _bool_filter("community_chat_joined")
"""Match service messages for a user joining the chat from a community.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

ton_wallet_transfer = _bool_filter("ton_wallet_transfer")
"""Match service messages for a transfer with a TON wallet.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

passport_data = _bool_filter("passport_data")
"""Match service messages with Telegram Passport data a user shared with the bot.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

live_photo = _bool_filter("live_photo")
"""Match live photo messages (``Message.live_photo``); :data:`photo` matches them
too.

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

widget = _bool_filter("widget")
"""Match messages with an HTML widget (``Message.widget``).

New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.
"""

scheduled = _bool_filter("scheduled")
"""Match messages that were just scheduled, rather than sent
(``Message.scheduled``).
"""
from_scheduled = _bool_filter("from_scheduled")
"""Match messages sent automatically when their scheduled time came
(``Message.from_scheduled``).
"""

# -- chat-type filters -------------------------------------------------------


async def private_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type in {enums.ChatType.PRIVATE, enums.ChatType.BOT})


private = create(private_filter)
"""Match messages in private chats, with users or bots."""


async def group_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type in {enums.ChatType.GROUP, enums.ChatType.SUPERGROUP})


group = create(group_filter)
"""Match messages in basic groups and supergroups."""


async def channel_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type == enums.ChatType.CHANNEL)


channel = create(channel_filter)
"""Match messages in channels."""

# -- command filter -----------------------------------------------------------


def command(
    commands: str | list[str],
    prefixes: str | list[str] | None = "/",
    case_sensitive: bool = False,
) -> Filter:
    """Match commands: messages whose text (or caption) starts with a prefix and a command.

    A command may be followed by the bot's own username (``/start@your_bot``);
    one addressed to another bot doesn't match. On a match,
    ``message.command`` is set to ``[command, *args]``: the command without
    its prefix, then the arguments split on whitespace, where a quoted
    argument (``"two words"``) stays whole. It is ``None`` when the filter
    doesn't match. The parsing matches Pyrogram's, except that command names
    are matched literally (Pyrogram fails on names with regex
    metacharacters).

    Args:
        commands: The command, or a list of commands, without the prefix.
        prefixes: The prefix, or a list of prefixes, a command must start
            with. ``None`` or an empty string matches commands with no
            prefix.
        case_sensitive: Match the commands' case exactly. By default
            ``/Start`` matches ``"start"`` too.

    Returns:
        A filter for messages carrying one of the commands.

    Example:
        ```python
        from oxigram import filters


        @app.on_message(filters.command(["start", "help"], prefixes=["/", "!"]))
        async def start(client, message):
            command, *args = message.command
            await message.reply_text(f"{command} called with {args}")
        ```
    """
    # The parsing runs in the native core (`_oxigram.parse_command`), pinned to
    # Pyrogram 2.0.106 by the golden corpus `tests/parse_command.jsonl`.

    async def func(flt: Filter, client: Client, message: Message) -> bool:
        username = (client.me.username or "") if client.me else ""
        text = message.text or message.caption
        message.command = None

        if not text:
            return False

        parsed = bridge.load_native().parse_command(
            text,
            list(flt.prefixes),  # type: ignore[attr-defined]
            list(flt.commands),  # type: ignore[attr-defined]
            username,
            bool(flt.case_sensitive),  # type: ignore[attr-defined]
        )
        if parsed is None:
            return False

        cmd, args = parsed
        message.command = [cmd, *args]
        return True

    command_set = (
        {c if case_sensitive else c.lower() for c in commands}
        if isinstance(commands, list)
        else {commands if case_sensitive else commands.lower()}
    )

    prefix_list: list[str] = []
    if prefixes is not None:
        prefix_list = prefixes if isinstance(prefixes, list) else [prefixes]
    prefix_set = set(prefix_list) if prefix_list else {""}

    return create(
        func,
        "CommandFilter",
        commands=command_set,
        prefixes=prefix_set,
        case_sensitive=case_sensitive,
    )


# -- regex filter --------------------------------------------------------------


def regex(pattern: str | Pattern, flags: int = 0) -> Filter:
    """Match updates whose text matches a regular expression.

    The pattern is searched for in a message's text (or caption), a callback
    query's ``data``, or an inline query's ``query``. On a match, the
    update's ``matches`` is the list of every match (:class:`re.Match`
    objects); callback data that is bytes never matches.

    Args:
        pattern: The regular expression, as a string or a compiled pattern.
        flags: :mod:`re` flags to compile a string ``pattern`` with; ignored
            for a compiled pattern.

    Returns:
        A filter for messages, callback queries and inline queries whose
        text matches.

    Raises:
        ValueError: When the filter checks an update that is not a message,
            callback query or inline query.

    Example:
        ```python
        from oxigram import filters


        @app.on_callback_query(filters.regex(r"^page_(\\d+)$"))
        async def page(client, callback_query):
            number = int(callback_query.matches[0].group(1))
            await callback_query.answer(f"Page {number}")
        ```
    """

    async def func(flt: Filter, _: Client, update: Update) -> bool:
        if isinstance(update, Message):
            value = update.text or update.caption
        elif isinstance(update, CallbackQuery):
            # binary callback data never matches a text pattern
            value = update.data if isinstance(update.data, str) else None
        elif isinstance(update, InlineQuery):
            value = update.query
        else:
            raise ValueError(f"Regex filter doesn't work with {type(update)}")

        if value:
            update.matches = list(flt.p.finditer(value)) or None  # type: ignore[attr-defined]

        return bool(update.matches)

    return create(
        func,
        "RegexFilter",
        p=pattern if isinstance(pattern, Pattern) else re.compile(pattern, flags),
    )


# -- set-backed filters ----------------------------------------------------------


# noinspection PyPep8Naming
class user(Filter, set):  # type: ignore[misc]  # Filter's operators win the MRO
    """Match messages sent by one or more users.

    The filter is a set of user ids and usernames, so you can change it while
    the bot runs with ``.add()`` and ``.discard()`` (add usernames in
    lowercase, without ``@``).

    Args:
        users: A user, or a list of users: numeric user ids, usernames
            (with or without ``@``, case-insensitive), or ``"me"`` /
            ``"self"`` for yourself. Matches nothing when left out.

    Example:
        ```python
        from oxigram import filters


        @app.on_message(filters.user(["username", 123456789]))
        async def from_friends(client, message):
            ...
        ```
    """

    def __init__(self, users: int | str | list[int | str] | None = None) -> None:
        users = [] if users is None else users if isinstance(users, list) else [users]

        super().__init__(
            "me" if u in ["me", "self"] else u.lower().strip("@") if isinstance(u, str) else u
            for u in users
        )

    async def __call__(self, _: Client, message: Message) -> bool:
        return bool(
            message.from_user
            and (
                message.from_user.id in self
                or (message.from_user.username and message.from_user.username.lower() in self)
                or ("me" in self and message.from_user.is_self)
            )
        )


# noinspection PyPep8Naming
class chat(Filter, set):  # type: ignore[misc]  # Filter's operators win the MRO
    """Match messages sent in one or more chats.

    The filter is a set of chat ids and usernames, so you can change it while
    the bot runs with ``.add()`` and ``.discard()`` (add usernames in
    lowercase, without ``@``).

    Args:
        chats: A chat, or a list of chats: numeric chat ids or usernames
            (with or without ``@``, case-insensitive). ``"me"`` or
            ``"self"`` matches messages from yourself that aren't
            outgoing. Matches nothing when left out.

    Example:
        ```python
        from oxigram import filters


        @app.on_message(filters.chat(-1001234567890) & filters.text)
        async def in_my_group(client, message):
            ...
        ```
    """

    def __init__(self, chats: int | str | list[int | str] | None = None) -> None:
        chats = [] if chats is None else chats if isinstance(chats, list) else [chats]

        super().__init__(
            "me" if c in ["me", "self"] else c.lower().strip("@") if isinstance(c, str) else c
            for c in chats
        )

    async def __call__(self, _: Client, message: Message) -> bool:
        return bool(
            message.chat
            and (
                message.chat.id in self
                or (message.chat.username and message.chat.username.lower() in self)
                or (
                    "me" in self
                    and message.from_user
                    and message.from_user.is_self
                    and not message.outgoing
                )
            )
        )


__all__ = [
    "CUSTOM_FILTER_NAME",
    "AndFilter",
    "Filter",
    "InvertFilter",
    "OrFilter",
    "all",
    "animation",
    "audio",
    "boost_added",
    "bot",
    "caption",
    "channel",
    "channel_chat_created",
    "chat",
    "chat_background_set",
    "chat_owner_changed",
    "chat_owner_left",
    "chat_shared",
    "checklist",
    "checklist_tasks_added",
    "checklist_tasks_done",
    "command",
    "community_chat_added",
    "community_chat_joined",
    "community_chat_removed",
    "contact",
    "create",
    "delete_chat_photo",
    "dice",
    "direct_message_price_changed",
    "direct_messages_topic",
    "document",
    "forum_topic_closed",
    "forum_topic_created",
    "forum_topic_edited",
    "forum_topic_reopened",
    "forwarded",
    "from_scheduled",
    "game",
    "game_high_score",
    "general_forum_topic_hidden",
    "general_forum_topic_unhidden",
    "gift",
    "gift_upgrade_sent",
    "giveaway",
    "giveaway_completed",
    "giveaway_created",
    "giveaway_winners",
    "group",
    "group_chat_created",
    "incoming",
    "inline_keyboard",
    "invoice",
    "left_chat_member",
    "linked_channel",
    "live_photo",
    "location",
    "managed_bot_created",
    "me",
    "media",
    "media_group",
    "media_spoiler",
    "mentioned",
    "message_auto_delete_timer_changed",
    "migrate_from_chat_id",
    "migrate_to_chat_id",
    "new_chat_members",
    "new_chat_photo",
    "new_chat_title",
    "outgoing",
    "paid_media",
    "paid_message_price_changed",
    "paid_messages_waived",
    "passport_data",
    "photo",
    "pinned_message",
    "poll",
    "poll_option_added",
    "poll_option_deleted",
    "private",
    "proximity_alert_triggered",
    "refunded_payment",
    "regex",
    "reply",
    "reply_keyboard",
    "scheduled",
    "service",
    "sticker",
    "story",
    "successful_payment",
    "suggested_post_approval_failed",
    "suggested_post_approved",
    "suggested_post_declined",
    "suggested_post_info",
    "suggested_post_paid",
    "suggested_post_refunded",
    "supergroup_chat_created",
    "text",
    "ton_wallet_transfer",
    "topic_message",
    "unique_gift",
    "user",
    "users_shared",
    "venue",
    "via_bot",
    "video",
    "video_chat_ended",
    "video_chat_members_invited",
    "video_chat_started",
    "video_note",
    "voice",
    "web_page",
    "widget",
    "write_access_allowed",
]
