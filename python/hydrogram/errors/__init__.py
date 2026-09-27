"""Drop-in shim: oxigram's error hierarchy under ``hydrogram.errors``."""

from __future__ import annotations

from .exceptions import *  # noqa: F403
from .exceptions import __all__  # noqa: F401
