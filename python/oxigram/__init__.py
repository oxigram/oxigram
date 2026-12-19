"""oxigram — Pyrogram-compatible Telegram MTProto client, powered by grammers (Rust)."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _dist_version

# Cargo.toml holds the version; maturin writes it into the installed metadata.
try:
    __version__ = _dist_version("oxigram")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0+unknown"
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
