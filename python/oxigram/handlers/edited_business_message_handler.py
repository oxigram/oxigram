from __future__ import annotations

from .handler import Handler


class EditedBusinessMessageHandler(Handler):
    """A handler for edited messages in a connected business account's chats.

    The callback is called as ``async def callback(client, message)`` with
    the edited :class:`~oxigram.types.Message`, whose
    ``business_connection_id`` names the connection. They reach only this
    handler, never :attr:`~oxigram.Client.on_edited_message`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_edited_business_message`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import EditedBusinessMessageHandler


        async def business_edit(client, message):
            print(message.id, message.edit_date)


        app.add_handler(EditedBusinessMessageHandler(business_edit))
        ```
    """
