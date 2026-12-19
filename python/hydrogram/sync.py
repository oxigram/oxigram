"""Drop-in shim: synchronous use (see ``oxigram.sync``) under ``hydrogram.sync``."""

from __future__ import annotations

from oxigram import compose, idle
from oxigram.sync import async_to_sync, wrap

__all__ = ["async_to_sync", "compose", "idle", "wrap"]
