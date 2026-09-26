"""Pyrogram-compatible error hierarchy.

Errors from the native core arrive as ``OxigramError`` with a JSON payload and
are mapped here by :meth:`from_native` (called from the client). The class set
is intentionally small in the PoC; the full RPC error table is generated in M2.
"""

from __future__ import annotations

import json
from typing import Any, Optional, Union

__all__ = [
    "StopPropagation",
    "ContinuePropagation",
    "StopTransmission",
    "RPCError",
    "UnknownError",
    "FloodWait",
    "SlowmodeWait",
    "OxigramError",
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

    ID: Optional[str] = None
    CODE: Optional[int] = None
    NAME: Optional[str] = None
    MESSAGE: str = "{value}"

    def __init__(
        self,
        value: Any = None,
        rpc_name: Optional[str] = None,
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
            self.value: Union[int, str, None] = int(value)
        except (ValueError, TypeError):
            self.value = value


class UnknownError(RPCError):
    CODE = 520
    MESSAGE = "{value}"


class FloodWait(RPCError):
    ID = "FLOOD_WAIT_X"
    CODE = 420
    MESSAGE = "A wait of {value} seconds is required"


class SlowmodeWait(FloodWait):
    ID = "SLOWMODE_WAIT_X"
    MESSAGE = "A wait of {value} seconds is required to send messages in this chat"


class OxigramError(Exception):
    """A fault raised by the native core that is not an RPC error."""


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
        if name.startswith("FLOOD_WAIT"):
            return FloodWait(value, rpc_name=name)
        if name.startswith("SLOWMODE_WAIT"):
            return SlowmodeWait(value, rpc_name=name)
        return UnknownError(f"[{data.get('code')} {name}]", rpc_name=name)

    if kind in ("dropped", "io", "transport"):
        return ConnectionError(message)

    return OxigramError(message)
