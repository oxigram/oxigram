"""Drop-in shim: exposes the oxigram implementation under Hydrogram's import
paths (Hydrogram is AmanoTeam's Pyrogram fork, so the surface mirrors
Pyrogram's plus Hydrogram's additions: ``helpers``, ``errors.exceptions``,
``raw``).

IMPORTANT: install this *instead of* real Hydrogram, not alongside it (one of
the two would win the import). Written clean-room — no Hydrogram code is used;
the extra helpers are re-implemented from their documented behavior.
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
