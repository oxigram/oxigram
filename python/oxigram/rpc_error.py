"""Telegram RPC errors: the base class and one family class per error code.

The named errors (``PeerIdInvalid``, ``FloodWait``, …) subclass these
families and are generated into ``_rpc_errors.py``. An error id missing from
that table is raised as its family, as in Pyrogram: no ``ID``, and the code
and id in ``value`` (``[400 SOMETHING_NEW]``).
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
    NAME = "See Other"


class BadRequest(RPCError):
    CODE = 400
    NAME = "Bad Request"


class Unauthorized(RPCError):
    CODE = 401
    NAME = "Unauthorized"


class Forbidden(RPCError):
    CODE = 403
    NAME = "Forbidden"


class NotFound(RPCError):
    CODE = 404
    NAME = "Not Found"


class NotAcceptable(RPCError):
    CODE = 406
    NAME = "Not Acceptable"


class Flood(RPCError):
    CODE = 420
    NAME = "Flood"


class InternalServerError(RPCError):
    CODE = 500
    NAME = "Internal Server Error"


class ServiceUnavailable(RPCError):
    CODE = 503
    NAME = "Service Unavailable"


class UnknownError(RPCError):
    CODE = 520
    NAME = "Unknown error"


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
