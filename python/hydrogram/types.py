"""Drop-in shim: oxigram's types under ``hydrogram.types``.

A star re-export keeps every class the *same object* as
``oxigram.types.X`` (is-comparison safe), and in sync as tiers land.
"""

from __future__ import annotations

from oxigram.types import *  # noqa: F403
from oxigram.types import __all__  # noqa: F401
