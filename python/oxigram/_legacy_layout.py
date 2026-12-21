"""Pyrogram 2.0.106's module layout, registered under a shim's prefix.

Pyrogram code imports from deep paths as well as from the packages:
``from pyrogram.errors.exceptions.bad_request_400 import PeerIdInvalid``,
``from pyrogram.types.messages_and_media.message import Message``,
``from pyrogram.handlers.message_handler import MessageHandler``. oxigram is
laid out differently, so :func:`install` puts a module for each of those paths
in ``sys.modules``, re-exporting the same oxigram objects. The tables below
name what each Pyrogram module exported; a leaf module of a subpackage is
named after its class in snake case (``ChatMemberUpdated`` lives in
``chat_member_updated``).

The error modules are not listed: each code's module holds that code's family
and every generated error that subclasses it, so they follow
``scripts/rpc_errors.csv``.
"""

from __future__ import annotations

import re
import sys
import types as _types
from typing import Any

from . import enums, errors, handlers, types
from .rpc_error import RPCError
from .types.formatted import Link, Str

# Subpackage of pyrogram.types -> the classes it exports.
TYPES_PACKAGES: dict[str, tuple[str, ...]] = {
    "authorization": ("SentCode", "TermsOfService"),
    "bots_and_keyboards": (
        "BotCommand",
        "BotCommandScope",
        "BotCommandScopeAllChatAdministrators",
        "BotCommandScopeAllGroupChats",
        "BotCommandScopeAllPrivateChats",
        "BotCommandScopeChat",
        "BotCommandScopeChatAdministrators",
        "BotCommandScopeChatMember",
        "BotCommandScopeDefault",
        "CallbackGame",
        "CallbackQuery",
        "ForceReply",
        "GameHighScore",
        "InlineKeyboardButton",
        "InlineKeyboardMarkup",
        "KeyboardButton",
        "LoginUrl",
        "MenuButton",
        "MenuButtonCommands",
        "MenuButtonDefault",
        "MenuButtonWebApp",
        "ReplyKeyboardMarkup",
        "ReplyKeyboardRemove",
        "SentWebAppMessage",
        "WebAppInfo",
    ),
    "inline_mode": (
        "ChosenInlineResult",
        "InlineQuery",
        "InlineQueryResult",
        "InlineQueryResultAnimation",
        "InlineQueryResultArticle",
        "InlineQueryResultAudio",
        "InlineQueryResultCachedAnimation",
        "InlineQueryResultCachedAudio",
        "InlineQueryResultCachedDocument",
        "InlineQueryResultCachedPhoto",
        "InlineQueryResultCachedSticker",
        "InlineQueryResultCachedVideo",
        "InlineQueryResultCachedVoice",
        "InlineQueryResultContact",
        "InlineQueryResultDocument",
        "InlineQueryResultLocation",
        "InlineQueryResultPhoto",
        "InlineQueryResultVenue",
        "InlineQueryResultVideo",
        "InlineQueryResultVoice",
    ),
    "input_media": (
        "InputMedia",
        "InputMediaAnimation",
        "InputMediaAudio",
        "InputMediaDocument",
        "InputMediaPhoto",
        "InputMediaVideo",
        "InputPhoneContact",
    ),
    "input_message_content": ("InputMessageContent", "InputTextMessageContent"),
    "messages_and_media": (
        "Animation",
        "Audio",
        "Contact",
        "Dice",
        "Document",
        "Game",
        "Location",
        "Message",
        "MessageEntity",
        "MessageReactions",
        "Photo",
        "Poll",
        "PollOption",
        "Reaction",
        "Sticker",
        "StrippedThumbnail",
        "Thumbnail",
        "Venue",
        "Video",
        "VideoNote",
        "Voice",
        "WebAppData",
        "WebPage",
    ),
    "user_and_chats": (
        "Chat",
        "ChatAdminWithInviteLinks",
        "ChatEvent",
        "ChatEventFilter",
        "ChatInviteLink",
        "ChatJoinRequest",
        "ChatJoiner",
        "ChatMember",
        "ChatMemberUpdated",
        "ChatPermissions",
        "ChatPhoto",
        "ChatPreview",
        "ChatPrivileges",
        "ChatReactions",
        "Dialog",
        "EmojiStatus",
        "InviteLinkImporter",
        "Restriction",
        "User",
        "VideoChatEnded",
        "VideoChatMembersInvited",
        "VideoChatScheduled",
        "VideoChatStarted",
    ),
}

# Modules of pyrogram.types itself, and the leaf modules that export more
# than their own class.
TYPES_MODULES: dict[str, tuple[str, ...]] = {
    "list": ("List",),
    "object": ("Object",),
    "update": ("Update",),
}
LEAF_EXTRAS: dict[str, tuple[str, ...]] = {
    "messages_and_media.message": ("Str",),
    "user_and_chats.user": ("Link",),
}

HANDLERS = (
    "CallbackQueryHandler",
    "ChatJoinRequestHandler",
    "ChatMemberUpdatedHandler",
    "ChosenInlineResultHandler",
    "DeletedMessagesHandler",
    "DisconnectHandler",
    "EditedMessageHandler",
    "Handler",
    "InlineQueryHandler",
    "MessageHandler",
    "PollHandler",
    "RawUpdateHandler",
    "UserStatusHandler",
)

ENUMS = (
    "AutoName",
    "ChatAction",
    "ChatEventAction",
    "ChatMemberStatus",
    "ChatMembersFilter",
    "ChatType",
    "MessageEntityType",
    "MessageMediaType",
    "MessageServiceType",
    "MessagesFilter",
    "NextCodeType",
    "ParseMode",
    "PollType",
    "SentCodeType",
    "UserStatus",
)

# pyrogram.errors.exceptions.<module> -> the error code it holds
ERROR_MODULES: dict[str, int] = {
    "see_other_303": 303,
    "bad_request_400": 400,
    "unauthorized_401": 401,
    "forbidden_403": 403,
    "not_acceptable_406": 406,
    "flood_420": 420,
    "internal_server_error_500": 500,
    "service_unavailable_503": 503,
}

# Classes oxigram.types does not export under these names (its Link is a
# poll media type; this one is the mention link User.mention returns).
_EXTRA_OBJECTS: dict[str, Any] = {"Str": Str, "Link": Link}
_INSTALLED: set[str] = set()


def snake_case(name: str) -> str:
    """``ChatMemberUpdated`` -> ``chat_member_updated``."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def errors_with_code(code: int) -> dict[str, type[RPCError]]:
    """The code's family class and every named error under it, by name."""
    found: dict[str, type[RPCError]] = {}
    for name in errors.__all__:
        value = getattr(errors, name)
        if isinstance(value, type) and issubclass(value, RPCError) and code == value.CODE:
            found[name] = value
    return found


def _module(name: str, objects: dict[str, Any], *, package: bool = False) -> _types.ModuleType:
    module = _types.ModuleType(name, f"Pyrogram's {name} module, re-exporting oxigram objects.")
    module.__dict__.update(objects)
    module.__all__ = sorted(objects)  # type: ignore[attr-defined]
    if package:
        module.__path__ = []  # type: ignore[attr-defined]
    return module


def _register(name: str, module: _types.ModuleType) -> None:
    sys.modules[name] = module
    parent, _, attribute = name.rpartition(".")
    setattr(sys.modules[parent], attribute, module)


def _pick(source: Any, names: tuple[str, ...]) -> dict[str, Any]:
    picked = {}
    for name in names:
        value = _EXTRA_OBJECTS.get(name, getattr(source, name, None))
        if value is not None:
            picked[name] = value
    return picked


def _install_leaves(
    package: str, source: Any, names: tuple[str, ...], extras_key: str = ""
) -> None:
    for name in names:
        leaf = snake_case(name)
        extras = LEAF_EXTRAS.get(f"{extras_key}.{leaf}" if extras_key else leaf, ())
        _register(f"{package}.{leaf}", _module(f"{package}.{leaf}", _pick(source, (name, *extras))))


def install(prefix: str) -> None:
    """Register Pyrogram's module paths under ``prefix`` (``pyrogram``,
    ``hydrogram``). The prefix's ``errors``, ``types``, ``handlers`` and
    ``enums`` modules must already be imported. Idempotent per prefix."""
    if prefix in _INSTALLED:
        return
    _INSTALLED.add(prefix)

    # errors.exceptions.<code module> and errors.rpc_error
    exceptions_name = f"{prefix}.errors.exceptions"
    if exceptions_name not in sys.modules:
        everything: dict[str, Any] = {}
        for code in ERROR_MODULES.values():
            everything.update(errors_with_code(code))
        _register(exceptions_name, _module(exceptions_name, everything, package=True))
    for module_name, code in ERROR_MODULES.items():
        name = f"{exceptions_name}.{module_name}"
        _register(name, _module(name, {"RPCError": RPCError, **errors_with_code(code)}))
    rpc_error = f"{prefix}.errors.rpc_error"
    _register(rpc_error, _module(rpc_error, _pick(errors, ("RPCError", "UnknownError"))))

    for package, names in TYPES_PACKAGES.items():
        name = f"{prefix}.types.{package}"
        _register(name, _module(name, _pick(types, names), package=True))
        _install_leaves(name, types, names, package)
    for module_name, names in TYPES_MODULES.items():
        name = f"{prefix}.types.{module_name}"
        _register(name, _module(name, _pick(types, names)))

    _install_leaves(f"{prefix}.handlers", handlers, HANDLERS)
    _install_leaves(f"{prefix}.enums", enums, ENUMS)
