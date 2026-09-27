"""Pyrogram-compatible error hierarchy.

Errors from the native core arrive as ``OxigramError`` with a JSON payload and
are mapped here by :meth:`from_native` (called from the client). RPC errors
are classified by their numeric code into the same families Pyrogram uses
(``BadRequest``, ``Unauthorized``, ``Forbidden``, …) and, when the error name
is known, into the exact subclass (``PeerIdInvalid``, …).

Divergence from Pyrogram: unknown error *names* map to their code-family base
class (e.g. any unrecognized 400 is a ``BadRequest``), so bots can rely on
``except BadRequest``; Pyrogram raises ``UnknownError`` for names missing from
its generated table.
"""

from __future__ import annotations

import json
import re
from typing import Any

# Every public name of the module — the import shims re-export it with a
# star import, so anything missing here would vanish from pyrogram.errors /
# hydrogram.errors (the test suite pins this: every class defined in this
# module must be importable through both shims).
__all__ = [
    # unauthorized
    "AuthBytesInvalid",
    "AuthKeyUnregistered",
    # code families
    "BadRequest",
    # bad request
    "BotDomainInvalid",
    "ButtonDataInvalid",
    # forbidden
    "ChannelPrivate",
    "ChatAdminRequired",
    "ChatWriteForbidden",
    # control flow
    "ContinuePropagation",
    "EntityTooLarge",
    "FilePart0Missing",
    "FilePartMissing",
    "FloodWait",
    "Forbidden",
    "InternalServerError",
    "MediaEmpty",
    "MessageIdInvalid",
    "MessageIdsEmpty",
    # see-other
    "NetworkMigrate",
    "NotAcceptable",
    "NotFound",
    # bridge
    "OxigramError",
    "PasswordHashInvalid",
    "PeerIdInvalid",
    "PhoneCodeEmpty",
    "PhoneCodeExpired",
    "PhoneCodeInvalid",
    "PhoneMigrate",
    "PhoneNumberBanned",
    "PhoneNumberInvalid",
    "PhoneNumberUnoccupied",
    "QueryIdInvalid",
    "RPCError",
    "RightForbidden",
    "SeeOther",
    "SessionPasswordNeeded",
    "SlowmodeWait",
    "StickersetInvalid",
    "StopPropagation",
    "StopTransmission",
    "Unauthorized",
    "UnknownError",
    "UserAlreadyParticipant",
    "UserBannedInChannel",
    "UserIdInvalid",
    "UserIsBot",
    "UserMigrate",
    "UserNotParticipant",
    "UserRestricted",
    "UsernameInvalid",
    "UsernameNotOccupied",
    "from_native",
]


class StopPropagation(StopAsyncIteration):
    """Raise inside a handler to stop the update from being handled further."""


class ContinuePropagation(StopAsyncIteration):
    """Raise inside a handler to pass the update to the next handler in the same group."""


class StopTransmission(Exception):
    """Raised to stop a file transmission."""


class RPCError(Exception):
    """Base class for Telegram RPC errors."""

    ID: str | None = None
    CODE: int | None = None
    NAME: str | None = None
    MESSAGE: str = "{value}"

    def __init__(
        self,
        value: Any = None,
        rpc_name: str | None = None,
        is_unknown: bool = False,
        is_signed: bool = False,
    ) -> None:
        super().__init__(
            "Telegram says: [{}{} {}] - {} {}".format(
                "-" if is_signed else "",
                self.CODE if self.CODE is not None else "?",
                self.ID or self.NAME or "RPC_ERROR",
                self.MESSAGE.format(value=value),
                f'(caused by "{rpc_name}")' if rpc_name else "",
            )
        )
        try:
            self.value: int | str | None = int(value)
        except (ValueError, TypeError):
            self.value = value


class SeeOther(RPCError):
    CODE = 303
    MESSAGE = "The request should be repeated, but redirected to a different DC"


class BadRequest(RPCError):
    CODE = 400
    MESSAGE = "The query was malformed or missing"


class Unauthorized(RPCError):
    CODE = 401
    MESSAGE = "The authorization key is invalid or not authorized"


class Forbidden(RPCError):
    CODE = 403
    MESSAGE = "You are not allowed to perform this action"


class NotFound(RPCError):
    CODE = 404
    MESSAGE = "The requested object was not found"


class NotAcceptable(RPCError):
    CODE = 406
    MESSAGE = "The query is not acceptable"


class FloodWait(RPCError):
    ID = "FLOOD_WAIT_X"
    CODE = 420
    MESSAGE = "A wait of {value} seconds is required"


class SlowmodeWait(FloodWait):
    ID = "SLOWMODE_WAIT_X"
    MESSAGE = "A wait of {value} seconds is required to send messages in this chat"


class InternalServerError(RPCError):
    CODE = 500
    MESSAGE = "An internal Telegram server error occurred"


class UnknownError(RPCError):
    CODE = 520
    MESSAGE = "{value}"


# ---------------------------------------------------------------------------
# Named errors (the subset real bots catch; every other name still maps to
# its code family via from_native).


class NetworkMigrate(SeeOther):
    NAME = "NETWORK_MIGRATE"


class PhoneMigrate(SeeOther):
    NAME = "PHONE_MIGRATE"


class UserMigrate(SeeOther):
    NAME = "USER_MIGRATE"


class PeerIdInvalid(BadRequest):
    NAME = "PEER_ID_INVALID"


class UserIdInvalid(BadRequest):
    NAME = "USER_ID_INVALID"


class UsernameInvalid(BadRequest):
    NAME = "USERNAME_INVALID"


class UsernameNotOccupied(BadRequest):
    NAME = "USERNAME_NOT_OCCUPIED"


class UserNotParticipant(BadRequest):
    NAME = "USER_NOT_PARTICIPANT"


class StickersetInvalid(BadRequest):
    NAME = "STICKERSET_INVALID"


class MessageIdInvalid(BadRequest):
    NAME = "MESSAGE_ID_INVALID"


class MessageIdsEmpty(BadRequest):
    NAME = "MESSAGE_IDS_EMPTY"


class MediaEmpty(BadRequest):
    NAME = "MEDIA_EMPTY"


class ChatAdminRequired(BadRequest):
    NAME = "CHAT_ADMIN_REQUIRED"


class ChatWriteForbidden(Forbidden):
    NAME = "CHAT_WRITE_FORBIDDEN"


class ChannelPrivate(Forbidden):
    NAME = "CHANNEL_PRIVATE"


class UserIsBot(BadRequest):
    NAME = "USER_IS_BOT"


class BotDomainInvalid(BadRequest):
    NAME = "BOT_DOMAIN_INVALID"


class ButtonDataInvalid(BadRequest):
    NAME = "BUTTON_DATA_INVALID"


class QueryIdInvalid(BadRequest):
    NAME = "QUERY_ID_INVALID"


class RightForbidden(Forbidden):
    NAME = "RIGHT_FORBIDDEN"


class UserRestricted(BadRequest):
    NAME = "USER_RESTRICTED"


class UserBannedInChannel(BadRequest):
    NAME = "USER_BANNED_IN_CHANNEL"


class UserAlreadyParticipant(BadRequest):
    NAME = "USER_ALREADY_PARTICIPANT"


class FilePartMissing(BadRequest):
    NAME = "FILE_PART_MISSING"


class FilePart0Missing(BadRequest):
    NAME = "FILE_PART0_MISSING"


class EntityTooLarge(BadRequest):
    NAME = "ENTITY_TOO_LARGE"


class AuthBytesInvalid(Unauthorized):
    NAME = "AUTH_BYTES_INVALID"


class AuthKeyUnregistered(Unauthorized):
    NAME = "AUTH_KEY_UNREGISTERED"


class SessionPasswordNeeded(Unauthorized):
    NAME = "SESSION_PASSWORD_NEEDED"
    "The two-step verification is enabled and a password is required"


class PhoneCodeInvalid(BadRequest):
    NAME = "PHONE_CODE_INVALID"


class PhoneCodeExpired(BadRequest):
    NAME = "PHONE_CODE_EXPIRED"


class PhoneCodeEmpty(BadRequest):
    NAME = "PHONE_CODE_EMPTY"


class PhoneNumberInvalid(BadRequest):
    NAME = "PHONE_NUMBER_INVALID"


class PhoneNumberUnoccupied(BadRequest):
    NAME = "PHONE_NUMBER_UNOCCUPIED"


class PhoneNumberBanned(BadRequest):
    NAME = "PHONE_NUMBER_BANNED"


class PasswordHashInvalid(BadRequest):
    NAME = "PASSWORD_HASH_INVALID"


class OxigramError(Exception):
    """A fault raised by the native core that is not an RPC error."""


# name (with any numeric suffix stripped) -> class
_NAMED_ERRORS: dict[str, type[RPCError]] = {
    # see-other
    "NETWORK_MIGRATE": NetworkMigrate,
    "PHONE_MIGRATE": PhoneMigrate,
    "USER_MIGRATE": UserMigrate,
    # bad request
    "PEER_ID_INVALID": PeerIdInvalid,
    "USER_ID_INVALID": UserIdInvalid,
    "USERNAME_INVALID": UsernameInvalid,
    "USERNAME_NOT_OCCUPIED": UsernameNotOccupied,
    "USER_NOT_PARTICIPANT": UserNotParticipant,
    "STICKERSET_INVALID": StickersetInvalid,
    "MESSAGE_ID_INVALID": MessageIdInvalid,
    "MESSAGE_IDS_EMPTY": MessageIdsEmpty,
    "MEDIA_EMPTY": MediaEmpty,
    "CHAT_ADMIN_REQUIRED": ChatAdminRequired,
    "USER_IS_BOT": UserIsBot,
    "BOT_DOMAIN_INVALID": BotDomainInvalid,
    "BUTTON_DATA_INVALID": ButtonDataInvalid,
    "QUERY_ID_INVALID": QueryIdInvalid,
    "USER_RESTRICTED": UserRestricted,
    "USER_BANNED_IN_CHANNEL": UserBannedInChannel,
    "USER_ALREADY_PARTICIPANT": UserAlreadyParticipant,
    "FILE_PART_MISSING": FilePartMissing,
    "FILE_PART0_MISSING": FilePart0Missing,
    "ENTITY_TOO_LARGE": EntityTooLarge,
    # forbidden
    "CHAT_WRITE_FORBIDDEN": ChatWriteForbidden,
    "CHANNEL_PRIVATE": ChannelPrivate,
    "RIGHT_FORBIDDEN": RightForbidden,
    # unauthorized
    "AUTH_BYTES_INVALID": AuthBytesInvalid,
    "AUTH_KEY_UNREGISTERED": AuthKeyUnregistered,
    "SESSION_PASSWORD_NEEDED": SessionPasswordNeeded,
    # auth flow
    "PHONE_CODE_INVALID": PhoneCodeInvalid,
    "PHONE_CODE_EXPIRED": PhoneCodeExpired,
    "PHONE_CODE_EMPTY": PhoneCodeEmpty,
    "PHONE_NUMBER_INVALID": PhoneNumberInvalid,
    "PHONE_NUMBER_UNOCCUPIED": PhoneNumberUnoccupied,
    "PHONE_NUMBER_BANNED": PhoneNumberBanned,
    "PASSWORD_HASH_INVALID": PasswordHashInvalid,
}

_CODE_FAMILIES: dict[int, type[RPCError]] = {
    303: SeeOther,
    400: BadRequest,
    401: Unauthorized,
    403: Forbidden,
    404: NotFound,
    406: NotAcceptable,
    420: FloodWait,
    429: FloodWait,
    500: InternalServerError,
}

_STRIP_SUFFIX = re.compile(r"_\d+$")


def from_native(payload: str) -> BaseException:
    """Build the right exception instance from a native ``OxigramError`` payload."""
    try:
        data = json.loads(payload)
    except (ValueError, TypeError):
        return OxigramError(payload)

    kind = data.get("kind")
    message = data.get("message") or "unknown core error"

    if kind == "rpc":
        name = data.get("name") or ""
        value = data.get("value")
        code = data.get("code")

        base = name.upper()
        if base.startswith("FLOOD_WAIT"):
            return FloodWait(value, rpc_name=name)
        if base.startswith("SLOWMODE_WAIT"):
            return SlowmodeWait(value, rpc_name=name)

        stripped = _STRIP_SUFFIX.sub("", base)
        if stripped in _NAMED_ERRORS:
            return _NAMED_ERRORS[stripped](value, rpc_name=name)

        family = _CODE_FAMILIES.get(int(code or 0), UnknownError)
        error = family(value, rpc_name=name, is_unknown=True)
        error.NAME = base or None
        return error

    if kind in ("dropped", "io", "transport"):
        return ConnectionError(message)

    # Pyrogram raises ValueError for file ids that are not photos (and for
    # anything that does not decode at all) — keep the contract.
    if kind == "invalid_file_id":
        return ValueError(message)

    return OxigramError(message)
