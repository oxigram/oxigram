"""Typing view of ``oxigram.raw``.

``types`` / ``functions`` / ``all`` are not modules on disk: they are
installed lazily by :mod:`oxigram.raw.lazy` (real ``sys.modules`` entries
built from the bundled TL schema at import time), so no static module
exists for them — to type checkers they are ``Any``. What
:mod:`oxigram.raw.core` exports keeps its real types.
"""

from typing import Any

from . import lazy as lazy
from .core import TLObject, TLUnknown, layer, read_object

types: Any
functions: Any
all: Any

__all__ = ["TLObject", "TLUnknown", "layer", "read_object"]
