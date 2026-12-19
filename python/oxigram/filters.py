"""Pyrogram-compatible filters (same algebra and semantics)."""

from __future__ import annotations

import inspect
import re
from collections.abc import Callable
from functools import partial
from re import Pattern
from typing import TYPE_CHECKING, Any

from . import bridge, enums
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
    async def __call__(self, client: Client, update: Any) -> bool:
        raise NotImplementedError

    def __invert__(self) -> Filter:
        return InvertFilter(self)

    def __and__(self, other: Filter) -> Filter:
        return AndFilter(self, other)

    def __or__(self, other: Filter) -> Filter:
        return OrFilter(self, other)


class InvertFilter(Filter):
    def __init__(self, base: Filter) -> None:
        self.base = base

    async def __call__(self, client: Client, update: Any) -> bool:
        return not await _await(self.base, client, update)


class AndFilter(Filter):
    def __init__(self, base: Filter, other: Filter) -> None:
        self.base = base
        self.other = other

    async def __call__(self, client: Client, update: Any) -> bool:
        if not await _await(self.base, client, update):
            return False
        return await _await(self.other, client, update)


class OrFilter(Filter):
    def __init__(self, base: Filter, other: Filter) -> None:
        self.base = base
        self.other = other

    async def __call__(self, client: Client, update: Any) -> bool:
        if await _await(self.base, client, update):
            return True
        return await _await(self.other, client, update)


async def _await(filter: Filter, client: Client, update: Any) -> bool:
    """Call a filter, supporting both coroutine and plain functions."""
    if inspect.iscoroutinefunction(filter.__call__):
        return await filter(client, update)
    # custom filters built from plain functions run on the handler executor
    call: Any = partial(filter, client, update)
    return await client._require_loop().run_in_executor(client.executor, call)


CUSTOM_FILTER_NAME = "CustomFilter"


def create(func: Callable[..., Any], name: str | None = None, **kwargs: Any) -> Filter:
    """Create a custom filter from a ``(filter, client, update) -> bool`` callable."""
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


async def me_filter(_, __, m: Message) -> bool:
    return bool((m.from_user and m.from_user.is_self) or getattr(m, "outgoing", False))


me = create(me_filter)


async def bot_filter(_, __, m: Message) -> bool:
    return bool(m.from_user and m.from_user.is_bot)


bot = create(bot_filter)


async def incoming_filter(_, __, m: Message) -> bool:
    return not m.outgoing


incoming = create(incoming_filter)


async def outgoing_filter(_, __, m: Message) -> bool:
    return m.outgoing


outgoing = create(outgoing_filter)


async def text_filter(_, __, m: Message) -> bool:
    return bool(m.text)


text = create(text_filter)


async def reply_filter(_, __, m: Message) -> bool:
    return bool(m.reply_to_message_id)


reply = create(reply_filter)


async def caption_filter(_, __, m: Message) -> bool:
    return bool(m.caption)


caption = create(caption_filter)


async def media_filter(_, __, m: Message) -> bool:
    return bool(m.media)


media = create(media_filter)


async def service_filter(_, __, m: Message) -> bool:
    return bool(m.service)


service = create(service_filter)


async def mentioned_filter(_, __, m: Message) -> bool:
    return bool(m.mentioned)


mentioned = create(mentioned_filter)


async def via_bot_filter(_, __, m: Message) -> bool:
    return bool(m.via_bot)


via_bot = create(via_bot_filter)


async def forwarded_filter(_, __, m: Message) -> bool:
    return bool(m.forward_date)


forwarded = create(forwarded_filter)


async def linked_channel_filter(_, __, m: Message) -> bool:
    return bool(m.forward_from_chat and not m.from_user)


linked_channel = create(linked_channel_filter)

# -- media filters ------------------------------------------------------------
audio = _bool_filter("audio")
document = _bool_filter("document")
photo = _bool_filter("photo")
sticker = _bool_filter("sticker")
video = _bool_filter("video")
animation = _bool_filter("animation")
game = _bool_filter("game")
voice = _bool_filter("voice")
video_note = _bool_filter("video_note")
contact = _bool_filter("contact")
location = _bool_filter("location")
venue = _bool_filter("venue")
poll = _bool_filter("poll")
web_page = _bool_filter("web_page")
dice = _bool_filter("dice")
media_group = _bool_filter("media_group_id")
media_spoiler = _bool_filter("has_media_spoiler")


async def reply_keyboard_filter(_, __, m: Message) -> bool:
    return isinstance(m.reply_markup, ReplyKeyboardMarkup)


reply_keyboard = create(reply_keyboard_filter)


async def inline_keyboard_filter(_, __, m: Message) -> bool:
    return isinstance(m.reply_markup, InlineKeyboardMarkup)


inline_keyboard = create(inline_keyboard_filter)

# -- service-message filters ---------------------------------------------------
# `supergroup_chat_created` never matches, as in Pyrogram (a supergroup's
# creation is `channel_chat_created`).
new_chat_members = _bool_filter("new_chat_members")
left_chat_member = _bool_filter("left_chat_member")
new_chat_title = _bool_filter("new_chat_title")
new_chat_photo = _bool_filter("new_chat_photo")
delete_chat_photo = _bool_filter("delete_chat_photo")
group_chat_created = _bool_filter("group_chat_created")
supergroup_chat_created = _bool_filter("supergroup_chat_created")
channel_chat_created = _bool_filter("channel_chat_created")
migrate_to_chat_id = _bool_filter("migrate_to_chat_id")
migrate_from_chat_id = _bool_filter("migrate_from_chat_id")
pinned_message = _bool_filter("pinned_message")
game_high_score = _bool_filter("game_high_score")
video_chat_started = _bool_filter("video_chat_started")
video_chat_ended = _bool_filter("video_chat_ended")
video_chat_members_invited = _bool_filter("video_chat_members_invited")
# past Pyrogram 2.0.106 (not in the shims' filters)
forum_topic_created = _bool_filter("forum_topic_created")
forum_topic_edited = _bool_filter("forum_topic_edited")
forum_topic_closed = _bool_filter("forum_topic_closed")
forum_topic_reopened = _bool_filter("forum_topic_reopened")
general_forum_topic_hidden = _bool_filter("general_forum_topic_hidden")
general_forum_topic_unhidden = _bool_filter("general_forum_topic_unhidden")
topic_message = _bool_filter("is_topic_message")
story = _bool_filter("story")
users_shared = _bool_filter("users_shared")
chat_shared = _bool_filter("chat_shared")
scheduled = _bool_filter("scheduled")
from_scheduled = _bool_filter("from_scheduled")

# -- chat-type filters -------------------------------------------------------


async def private_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type in {enums.ChatType.PRIVATE, enums.ChatType.BOT})


private = create(private_filter)


async def group_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type in {enums.ChatType.GROUP, enums.ChatType.SUPERGROUP})


group = create(group_filter)


async def channel_filter(_, __, m: Message) -> bool:
    return bool(m.chat and m.chat.type == enums.ChatType.CHANNEL)


channel = create(channel_filter)

# -- command filter -----------------------------------------------------------


def command(
    commands: str | list[str],
    prefixes: str | list[str] | None = "/",
    case_sensitive: bool = False,
) -> Filter:
    """Filter commands, i.e. messages starting with "/" or any other custom prefix.

    On match, ``message.command`` is set to ``[command, *args]``, honoring quoted
    arguments. The parsing runs in the native core (``_oxigram.parse_command``),
    pinned to Pyrogram's behavior by the golden corpus ``tests/parse_command.jsonl``.
    """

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
    """Filter updates that match a regular expression, setting ``update.matches``."""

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
    """Filter messages coming from one or more users (ids or usernames)."""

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
    """Filter messages coming from one or more chats (ids or usernames)."""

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
    "bot",
    "caption",
    "channel",
    "channel_chat_created",
    "chat",
    "chat_shared",
    "command",
    "contact",
    "create",
    "delete_chat_photo",
    "dice",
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
    "group",
    "group_chat_created",
    "incoming",
    "inline_keyboard",
    "left_chat_member",
    "linked_channel",
    "location",
    "me",
    "media",
    "media_group",
    "media_spoiler",
    "mentioned",
    "migrate_from_chat_id",
    "migrate_to_chat_id",
    "new_chat_members",
    "new_chat_photo",
    "new_chat_title",
    "outgoing",
    "photo",
    "pinned_message",
    "poll",
    "private",
    "regex",
    "reply",
    "reply_keyboard",
    "scheduled",
    "service",
    "sticker",
    "story",
    "supergroup_chat_created",
    "text",
    "topic_message",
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
]
