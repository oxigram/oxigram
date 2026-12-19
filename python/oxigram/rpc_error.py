"""Telegram RPC errors: the base class and one family class per error code.

The named errors (``PeerIdInvalid``, ``FloodWait``, …) subclass these
families and are generated into ``_rpc_errors.py``.
"""

from __future__ import annotations

from typing import Any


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
        try:
            self.value: int | str | None = int(value)
        except (ValueError, TypeError):
            self.value = value
        self.rpc_name = rpc_name
        self.is_unknown = is_unknown
        self.is_signed = is_signed
        super().__init__(self._text())

    def _text(self) -> str:
        return "Telegram says: [{}{} {}] - {}{}".format(
            "-" if self.is_signed else "",
            self.CODE if self.CODE is not None else "?",
            self.ID or self.NAME or "RPC_ERROR",
            self.MESSAGE.format(value=self.value),
            f' (caused by "{self.rpc_name}")' if self.rpc_name else "",
        )


class SeeOther(RPCError):
    CODE = 303
    NAME = "SEE_OTHER"
    MESSAGE = "The request must be repeated, but directed to a different data center"


class BadRequest(RPCError):
    CODE = 400
    NAME = "BAD_REQUEST"
    MESSAGE = "The query contains errors"


class Unauthorized(RPCError):
    CODE = 401
    NAME = "UNAUTHORIZED"
    MESSAGE = "The authorization key is invalid or not authorized"


class Forbidden(RPCError):
    CODE = 403
    NAME = "FORBIDDEN"
    MESSAGE = "Privacy violation or missing rights"


class NotFound(RPCError):
    CODE = 404
    NAME = "NOT_FOUND"
    MESSAGE = "The requested object was not found"


class NotAcceptable(RPCError):
    CODE = 406
    NAME = "NOT_ACCEPTABLE"
    MESSAGE = "The request is not acceptable"


class Flood(RPCError):
    CODE = 420
    NAME = "FLOOD"
    MESSAGE = "The maximum allowed number of attempts was exceeded"


class InternalServerError(RPCError):
    CODE = 500
    NAME = "INTERNAL_SERVER_ERROR"
    MESSAGE = "An internal Telegram server error occurred"


class ServiceUnavailable(RPCError):
    CODE = 503
    NAME = "SERVICE_UNAVAILABLE"
    MESSAGE = "The service is temporarily unavailable"


class UnknownError(RPCError):
    CODE = 520
    NAME = "UNKNOWN"
    MESSAGE = "{value}"


# error code -> family class (429 is Telegram's other flood code)
CODE_FAMILIES: dict[int, type[RPCError]] = {
    family.CODE: family
    for family in (
        SeeOther,
        BadRequest,
        Unauthorized,
        Forbidden,
        NotFound,
        NotAcceptable,
        Flood,
        InternalServerError,
        ServiceUnavailable,
    )
    if family.CODE is not None
}
CODE_FAMILIES[429] = Flood

__all__ = [
    "BadRequest",
    "Flood",
    "Forbidden",
    "InternalServerError",
    "NotAcceptable",
    "NotFound",
    "RPCError",
    "SeeOther",
    "ServiceUnavailable",
    "Unauthorized",
    "UnknownError",
]
