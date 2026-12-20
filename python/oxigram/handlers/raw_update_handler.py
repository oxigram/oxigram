from __future__ import annotations

from .handler import Handler


class RawUpdateHandler(Handler):
    """A handler for every update, as raw Telegram objects.

    The callback is called as ``async def callback(client, update, users,
    chats)``: ``update`` is the raw ``Update*`` object from
    :mod:`oxigram.raw`, and ``users`` and ``chats`` are dicts of the raw
    users and chats that came with it, keyed by their bare ids. ``filters``
    is ignored: every update reaches the callback.

    The decorator form is :attr:`~oxigram.Client.on_raw_update`.

    Example:
        ```python
        from oxigram.handlers import RawUpdateHandler


        async def raw(client, update, users, chats):
            print(type(update).__name__)


        app.add_handler(RawUpdateHandler(raw))
        ```
    """
