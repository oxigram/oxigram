"""Drop-in shim: the client under ``hydrogram.client``."""

from __future__ import annotations

from oxigram.client.legacy import Client

__all__ = ["Client"]
