from __future__ import annotations

from .message_handler import MessageHandler


class EditedMessageHandler(MessageHandler):
    """A handler for edited messages.

    The callback is called as ``async def callback(client, message)`` with
    the :class:`~oxigram.types.Message` as it is after the edit.

    The decorator form is :attr:`~oxigram.Client.on_edited_message`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import EditedMessageHandler


        async def edited(client, message):
            print(message.id, message.text)


        app.add_handler(EditedMessageHandler(edited))
        ```
    """
