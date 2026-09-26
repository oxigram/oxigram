"""Oxigram — Pyrogram-compatible Telegram MTProto client, powered by grammers (Rust)."""

__version__ = "0.1.0"
__pyrogram_compat__ = "2.0.106"

from . import bridge, enums, errors, filters, handlers, types
from .client import Client, idle
from .errors import ContinuePropagation, StopPropagation, StopTransmission

__all__ = [
    "Client",
    "idle",
    "StopPropagation",
    "ContinuePropagation",
    "StopTransmission",
    "__version__",
]
