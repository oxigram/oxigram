from __future__ import annotations

from .handler import Handler


class DeletedBusinessMessagesHandler(Handler):
    """A handler for messages deleted from a connected business account's chats.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.BusinessMessagesDeleted` naming the chat and
    the deleted message ids.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_deleted_business_messages`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import DeletedBusinessMessagesHandler


        async def business_deleted(client, update):
            print(update.message_ids)


        app.add_handler(DeletedBusinessMessagesHandler(business_deleted))
        ```
    """
