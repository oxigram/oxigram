"""Drop-in shim: oxigram's error hierarchy under ``hydrogram.errors.exceptions``.

A star re-export keeps every class the *same object* as
``oxigram.errors.X`` and in sync as the hierarchy grows.
"""

from __future__ import annotations

from oxigram.errors import *  # noqa: F403
from oxigram.errors import __all__  # noqa: F401
