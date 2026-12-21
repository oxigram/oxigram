"""Drop-in shim: exposes the oxigram implementation under Hydrogram's import
paths (Hydrogram is AmanoTeam's Pyrogram fork, so the surface mirrors
Pyrogram's plus Hydrogram's additions: ``helpers``, ``errors.exceptions``,
``raw``).

IMPORTANT: install this *instead of* real Hydrogram, not alongside it (one of
the two would win the import). Written clean-room — no Hydrogram code is used;
the extra helpers are re-implemented from their documented behavior.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from oxigram import (
    ContinuePropagation,
    StopPropagation,
    StopTransmission,
    __version__,
    _legacy_layout,
    compose,
    idle,
)
from oxigram.sync import _sync_loop

from . import client, emoji, enums, errors, filters, handlers, raw, sync, types, utils
from .client import Client

# Pyrogram's module paths (errors.exceptions.bad_request_400,
# types.messages_and_media, handlers.message_handler, ...).
_legacy_layout.install(__name__)

# Pyrogram makes an event loop current on import, so a script can call
# asyncio.get_event_loop() (or start a scheduler) before run().
_sync_loop()

# Pyrogram's session layer decrypts on this executor; nothing here uses it,
# code that does still finds it. Its thread starts on first use.
crypto_executor = ThreadPoolExecutor(1, thread_name_prefix="CryptoWorker")

__all__ = [
    "Client",
    "ContinuePropagation",
    "StopPropagation",
    "StopTransmission",
    "__version__",
    "client",
    "compose",
    "crypto_executor",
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
