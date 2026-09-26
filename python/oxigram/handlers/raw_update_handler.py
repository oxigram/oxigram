from __future__ import annotations

from .handler import Handler


class RawUpdateHandler(Handler):
    """Handler that receives every raw update envelope dict.

    The callback is invoked as ``callback(client, raw, None, None)`` where
    ``raw`` is the native schema envelope (see DESIGN.md §2.2) — a documented
    divergence from Pyrogram, which passes raw TLObjects and user/chat maps.
    """
