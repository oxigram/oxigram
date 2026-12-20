from __future__ import annotations

from .handler import Handler


class GuestMessageHandler(Handler):
    """A handler for messages that summon the bot in chats it is not in (guest mode).

    The callback is called as ``async def callback(client, message)`` with
    the :class:`~oxigram.types.Message`, whose ``guest_query_id`` is the
    query to answer with :meth:`Client.answer_guest_query`, and whose
    ``reply_to_message`` is the message it replies to, when it replies to
    one. Guest messages reach only this handler, never
    :attr:`~oxigram.Client.on_message`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_guest_message`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import GuestMessageHandler


        async def guest_message(client, message):
            print(message.chat.id, message.text)


        app.add_handler(GuestMessageHandler(guest_message))
        ```
    """
