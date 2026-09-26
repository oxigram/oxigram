"""Loader for the native core.

In normal operation this imports the compiled extension ``oxigram._oxigram``
(typed via ``_oxigram.pyi``). Setting the environment variable
``OXIGRAM_FAKE_NATIVE`` to a JSONL script file swaps in ``oxigram._fakenative``
— an offline double of the native surface that replays scripted updates and
records outbound calls (DESIGN.md §8). Everything above the boundary then runs
for real, without Telegram.
"""

from __future__ import annotations

import os
from typing import Any, Optional

_native: Optional[Any] = None  # cached module object (real or fake)


def load_native() -> Any:
    global _native
    if _native is not None:
        return _native

    fake_script = os.environ.get("OXIGRAM_FAKE_NATIVE")
    if fake_script:
        from . import _fakenative

        _fakenative.configure(fake_script)
        _native = _fakenative
    else:
        try:
            from . import _oxigram
        except ImportError as e:
            raise ImportError(
                "the oxigram native module is not built; run `maturin develop` first"
            ) from e
        _native = _oxigram

    return _native


def is_fake() -> bool:
    return bool(os.environ.get("OXIGRAM_FAKE_NATIVE"))


def reset() -> None:
    """Forget the cached module (used by tests to switch modes)."""
    global _native
    _native = None
