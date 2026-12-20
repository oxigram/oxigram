from __future__ import annotations

from .handler import Handler


class StealthModeHandler(Handler):
    """A handler for changes to the account's story stealth mode.

    The callback is called as ``async def callback(client, stealth_mode)``
    with a :class:`~oxigram.types.StealthMode`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_stealth_mode`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import StealthModeHandler


        async def stealth(client, stealth_mode):
            print(stealth_mode.active_until_date)


        app.add_handler(StealthModeHandler(stealth))
        ```
    """
