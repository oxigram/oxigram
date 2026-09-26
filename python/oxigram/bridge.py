"""Loader for the native core.

Imports the compiled extension ``oxigram._oxigram`` (typed via
``_oxigram.pyi``) — the Rust MTProto engine. Everything above the
boundary talks to Telegram's own servers through it.
"""

from __future__ import annotations

from typing import Any

_native: Any | None = None  # cached module object


def load_native() -> Any:
    global _native
    if _native is not None:
        return _native

    try:
        from . import _oxigram
    except ImportError as e:
        raise ImportError(
            "the oxigram native module is not built; run `maturin develop` first"
        ) from e
    _native = _oxigram

    return _native
