"""Drop-in shim: exposes the oxigram implementation under pyrogram's import paths.

IMPORTANT: install this *instead of* real Pyrogram, not alongside it (one of
the two would win the import). Written clean-room — no Pyrogram code is used.
"""

from oxigram import (
    Client,
    ContinuePropagation,
    StopPropagation,
    StopTransmission,
    __version__,
    idle,
)

__version__ = __version__

from . import enums, errors, filters, handlers, types

__all__ = [
    "Client",
    "idle",
    "StopPropagation",
    "ContinuePropagation",
    "StopTransmission",
    "__version__",
]
