from __future__ import annotations

from .handler import Handler


class StoriesReadHandler(Handler):
    """A handler for the account seeing a chat's stories, on any of its devices.

    The callback is called as ``async def callback(client, update)`` with a
    :class:`~oxigram.types.StoriesRead`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_stories_read`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import StoriesReadHandler


        async def stories_read(client, update):
            print(update.chat.id, update.max_id)


        app.add_handler(StoriesReadHandler(stories_read))
        ```
    """
