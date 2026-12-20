from __future__ import annotations

from .handler import Handler


class ManagedBotHandler(Handler):
    """A handler for new managed bots and changes to their token or owner.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.ManagedBotUpdated` naming the user who created
    the bot and the bot.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_managed_bot`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ManagedBotHandler


        async def managed(client, update):
            print(update.bot.id)


        app.add_handler(ManagedBotHandler(managed))
        ```
    """
