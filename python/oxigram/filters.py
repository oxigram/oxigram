"""Pyrogram-compatible filters (same algebra and semantics, see DESIGN.md §4.2)."""

import inspect
import re
from typing import Callable, Union, List, Pattern

from . import enums
from .types import Message, Update


class Filter:
    async def __call__(self, client: "Client", update: Update):
        raise NotImplementedError

    def __invert__(self):
        return InvertFilter(self)

    def __and__(self, other):
        return AndFilter(self, other)

    def __or__(self, other):
        return OrFilter(self, other)


class InvertFilter(Filter):
    def __init__(self, base):
        self.base = base

    async def __call__(self, client, update):
        return not await _await(self.base, client, update)


class AndFilter(Filter):
    def __init__(self, base, other):
        self.base = base
        self.other = other

    async def __call__(self, client, update):
        # short circuit
        if not await _await(self.base, client, update):
            return False
        return await _await(self.other, client, update)


class OrFilter(Filter):
    def __init__(self, base, other):
        self.base = base
        self.other = other

    async def __call__(self, client, update):
        # short circuit
        if await _await(self.base, client, update):
            return True
        return await _await(self.other, client, update)


async def _await(filter, client, update):
    """Call a filter, supporting both coroutine and plain functions."""
    if inspect.iscoroutinefunction(filter.__call__):
        return await filter(client, update)
    return await client.loop.run_in_executor(
        client.executor, filter, client, update
    )


CUSTOM_FILTER_NAME = "CustomFilter"


def create(func: Callable, name: str = None, **kwargs) -> Filter:
    """Easily create a custom filter from a ``(filter, client, update) -> bool`` callable."""
    return type(
        name or func.__name__ or CUSTOM_FILTER_NAME,
        (Filter,),
        {"__call__": func, **kwargs},
    )()


# region basic filters

async def all_filter(_, __, ___):
    return True


all = create(all_filter)

async def me_filter(_, __, m: Message):
    return bool(m.from_user and m.from_user.is_self or getattr(m, "outgoing", False))


me = create(me_filter)

async def bot_filter(_, __, m: Message):
    return bool(m.from_user and m.from_user.is_bot)


bot = create(bot_filter)

async def incoming_filter(_, __, m: Message):
    return not m.outgoing


incoming = create(incoming_filter)

async def outgoing_filter(_, __, m: Message):
    return m.outgoing


outgoing = create(outgoing_filter)

async def text_filter(_, __, m: Message):
    return bool(m.text)


text = create(text_filter)

async def reply_filter(_, __, m: Message):
    return bool(m.reply_to_message_id)


reply = create(reply_filter)

async def caption_filter(_, __, m: Message):
    return bool(m.caption)


caption = create(caption_filter)

async def media_filter(_, __, m: Message):
    return bool(m.media)


media = create(media_filter)

async def service_filter(_, __, m: Message):
    return bool(m.service)


service = create(service_filter)

async def mentioned_filter(_, __, m: Message):
    return bool(m.mentioned)


mentioned = create(mentioned_filter)

async def via_bot_filter(_, __, m: Message):
    return bool(m.via_bot)


via_bot = create(via_bot_filter)

async def forwarded_filter(_, __, m: Message):
    return bool(m.forward_date)


forwarded = create(forwarded_filter)

# media-kind filters: kept for import compatibility; the corresponding message
# fields are None until media tiers land, so these match nothing yet.


def _make_bool_filter(field):
    async def func(_, __, m: Message):
        return bool(getattr(m, field, None))
    return create(func, f"{field}_filter")


for _field in (
    "audio", "document", "photo", "sticker", "video", "animation", "game",
    "voice", "video_note", "contact", "location", "venue", "poll", "web_page",
    "dice", "new_chat_members", "left_chat_member", "new_chat_title",
    "new_chat_photo", "delete_chat_photo", "group_chat_created",
    "supergroup_chat_created", "channel_chat_created", "migrate_to_chat_id",
    "migrate_from_chat_id", "pinned_message", "game_high_score",
    "video_chat_started", "video_chat_ended", "video_chat_members_invited",
    "media_group_id", "has_media_spoiler", "scheduled", "from_scheduled",
):
    globals()[_field] = _make_bool_filter(_field)

# endregion


# region chat-type filters

async def private_filter(_, __, m: Message):
    return bool(m.chat and m.chat.type in {enums.ChatType.PRIVATE, enums.ChatType.BOT})


private = create(private_filter)

async def group_filter(_, __, m: Message):
    return bool(m.chat and m.chat.type in {enums.ChatType.GROUP, enums.ChatType.SUPERGROUP})


group = create(group_filter)

async def channel_filter(_, __, m: Message):
    return bool(m.chat and m.chat.type == enums.ChatType.CHANNEL)


channel = create(channel_filter)

# endregion


# region command_filter

def command(commands: Union[str, List[str]], prefixes: Union[str, List[str]] = "/",
            case_sensitive: bool = False):
    """Filter commands, i.e. messages starting with "/" or any other custom prefix.

    On match, ``message.command`` is set to ``[command, *args]``, honoring quoted
    arguments — identical to Pyrogram's implementation.
    """
    command_re = re.compile(r"([\"'])(.*?)(?<!\\)\1|(\S+)")

    async def func(flt, client, message: Message):
        username = (client.me.username or "") if client.me else ""
        text = message.text or message.caption
        message.command = None

        if not text:
            return False

        for prefix in flt.prefixes:
            if not text.startswith(prefix):
                continue

            without_prefix = text[len(prefix):]

            for cmd in flt.commands:
                if not re.match(rf"^(?:{cmd}(?:@?{username})?)(?:\s|$)", without_prefix,
                                flags=re.IGNORECASE if not flt.case_sensitive else 0):
                    continue

                without_command = re.sub(rf"{cmd}(?:@?{username})?\s?", "", without_prefix,
                                         count=1,
                                         flags=re.IGNORECASE if not flt.case_sensitive else 0)

                # match.groups are 1-indexed, group(1) is the quote, group(2) is the
                # text between the quotes, group(3) is unquoted, whitespace-split text
                message.command = [cmd] + [
                    re.sub(r"\\([\"'])", r"\1", m.group(2) or m.group(3) or "")
                    for m in command_re.finditer(without_command)
                ]

                return True

        return False

    commands = commands if isinstance(commands, list) else [commands]
    commands = {c if case_sensitive else c.lower() for c in commands}

    prefixes = [] if prefixes is None else prefixes
    prefixes = prefixes if isinstance(prefixes, list) else [prefixes]
    prefixes = set(prefixes) if prefixes else {""}

    return create(
        func,
        "CommandFilter",
        commands=commands,
        prefixes=prefixes,
        case_sensitive=case_sensitive,
    )

# endregion


def regex(pattern: Union[str, Pattern], flags: int = 0):
    """Filter updates that match a regular expression, setting ``update.matches``."""

    async def func(flt, _, update: Update):
        if isinstance(update, Message):
            value = update.text or update.caption
        else:
            raise ValueError(f"Regex filter doesn't work with {type(update)}")

        if value:
            update.matches = list(flt.p.finditer(value)) or None

        return bool(update.matches)

    return create(
        func,
        "RegexFilter",
        p=pattern if isinstance(pattern, Pattern) else re.compile(pattern, flags),
    )


# noinspection PyPep8Naming
class user(Filter, set):
    """Filter messages coming from one or more users (ids or usernames)."""

    def __init__(self, users: Union[int, str, List[Union[int, str]]] = None):
        users = [] if users is None else users if isinstance(users, list) else [users]

        super().__init__(
            "me" if u in ["me", "self"]
            else u.lower().strip("@") if isinstance(u, str)
            else u for u in users
        )

    async def __call__(self, _, message: Message):
        return (message.from_user
                and (message.from_user.id in self
                     or (message.from_user.username
                         and message.from_user.username.lower() in self)
                     or ("me" in self
                         and message.from_user.is_self)))


# noinspection PyPep8Naming
class chat(Filter, set):
    """Filter messages coming from one or more chats (ids or usernames)."""

    def __init__(self, chats: Union[int, str, List[Union[int, str]]] = None):
        chats = [] if chats is None else chats if isinstance(chats, list) else [chats]

        super().__init__(
            "me" if c in ["me", "self"]
            else c.lower().strip("@") if isinstance(c, str)
            else c for c in chats
        )

    async def __call__(self, _, message: Message):
        return (message.chat
                and (message.chat.id in self
                     or (message.chat.username
                         and message.chat.username.lower() in self)
                     or ("me" in self
                         and message.from_user
                         and message.from_user.is_self
                         and not message.outgoing)))
