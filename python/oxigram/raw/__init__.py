"""Raw TL types and functions — the ``pyrogram.raw`` escape hatch (M3).

``oxigram.raw.types.X`` / ``oxigram.raw.functions.ns.Y`` are generated lazily
from the schema bundled with the native core (grammers' ``tl/api.tl``);
requests go through :meth:`oxigram.Client.invoke`. See
:mod:`oxigram.raw.core` for the wire machinery.
"""

from __future__ import annotations

from . import lazy
from .core import TLObject, TLUnknown, layer, read_object

# The module tree ({oxigram.raw}.types/.functions/.all) installs on import
# so dotted imports resolve too.
lazy.install(__name__)

__all__ = ["TLObject", "TLUnknown", "layer", "read_object"]
