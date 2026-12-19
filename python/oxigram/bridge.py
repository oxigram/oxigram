"""Loader for the native core, the compiled ``oxigram._oxigram`` extension.

Imported lazily so ``import oxigram`` works (and explains itself) before
the extension is built.
"""

from __future__ import annotations

from typing import Any


def load_native() -> Any:
    try:
        from . import _oxigram
    except ImportError as e:
        raise ImportError(
            "the oxigram native module is not built; run `maturin develop` first"
        ) from e
    return _oxigram
