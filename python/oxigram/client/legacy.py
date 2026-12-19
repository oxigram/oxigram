"""The `Client` the ``pyrogram`` and ``hydrogram`` shims export.

Those packages are compatibility layers frozen at Pyrogram 2.0.106: a bot
written for it must keep seeing exactly what Pyrogram showed it. oxigram's
own `Client` grows past that (new kinds of media, service messages,
entities and updates); this subclass only switches `_legacy` on, and every
addition an old bot could observe checks that flag and stays out of the
way. Purely additive surface (new methods, new optional arguments) needs no
check and is shared.
"""

from __future__ import annotations

from . import Client as _Client


class Client(_Client):
    """A Telegram MTProto client that behaves as Pyrogram 2.0.106's."""

    _legacy = True


__all__ = ["Client"]
