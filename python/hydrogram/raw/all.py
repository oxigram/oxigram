from __future__ import annotations

from oxigram import bridge

try:
    LAYER = bridge.load_native().LAYER
except Exception:
    LAYER = 0

layer = LAYER  # pyrogram.raw.all.layer / hydrogram.raw.all.layer
