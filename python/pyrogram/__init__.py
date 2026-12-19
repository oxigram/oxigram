"""Drop-in shim: exposes the oxigram implementation under pyrogram's import paths.

IMPORTANT: install this *instead of* real Pyrogram, not alongside it (one of
the two would win the import). Written clean-room — no Pyrogram code is used.
"""

from __future__ import annotations

from oxigram import (
    ContinuePropagation,
    StopPropagation,
    StopTransmission,
    __version__,
    compose,
    idle,
)
from oxigram.client.legacy import Client

from . import emoji, enums, errors, filters, handlers, raw, sync, types, utils

__all__ = [
    "Client",
    "ContinuePropagation",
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
    "sync",
    "types",
    "utils",
]
