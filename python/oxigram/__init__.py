"""oxigram — Pyrogram-compatible Telegram MTProto client, powered by grammers (Rust)."""

__version__ = "0.1.0"
__pyrogram_compat__ = "2.0.106"

from . import emoji, enums, errors, filters, handlers, raw, types
from .client import Client
from .client import compose as _compose
from .client import idle as _idle
from .errors import ContinuePropagation, StopPropagation, StopTransmission
from .parser import Parser
from .sync import async_to_sync, wrap_all

# Every coroutine method works without `await` too, as in Pyrogram (see
# `oxigram.sync`).
wrap_all()
idle = async_to_sync(_idle)
compose = async_to_sync(_compose)

__all__ = [
    "Client",
    "ContinuePropagation",
    "Parser",
    "StopPropagation",
    "StopTransmission",
    "__version__",
    "compose",
    "emoji",
    "enums",
    "errors",
    "filters",
    "handlers",
    "idle",
    "raw",
    "types",
]
