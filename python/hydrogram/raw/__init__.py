"""Drop-in shim: the oxigram raw TL layer under ``hydrogram.raw``.

The classes are generated lazily from the bundled schema (the raw-TL
escape hatch) — ``hydrogram.raw.types.X`` / ``hydrogram.raw.functions.ns.Y``
build on first access, and ``hydrogram.raw.all.layer`` reports the layer.
"""

from __future__ import annotations

from oxigram.raw import lazy
from oxigram.raw.core import TLObject, TLUnknown, read_object

lazy.install(__name__)

__all__ = ["TLObject", "TLUnknown", "read_object"]
