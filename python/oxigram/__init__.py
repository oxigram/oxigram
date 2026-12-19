"""Oxigram — Pyrogram-compatible Telegram MTProto client, powered by grammers (Rust)."""

__version__ = "0.1.0"
__pyrogram_compat__ = "2.0.106"

from . import enums, errors, filters, handlers, raw, types
from .client import Client, compose, idle
from .errors import ContinuePropagation, StopPropagation, StopTransmission
from .parser import Parser

__all__ = [
    "Client",
    "ContinuePropagation",
    "Parser",
    "StopPropagation",
    "StopTransmission",
    "__version__",
    "compose",
    "enums",
    "errors",
    "filters",
    "handlers",
    "idle",
    "raw",
    "types",
]
