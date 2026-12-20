from __future__ import annotations

from .handler import Handler


class ChatBoostHandler(Handler):
    """A handler for boosts added to or changed in a chat the bot administers.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.ChatBoostUpdated` holding the chat and the
    :class:`~oxigram.types.ChatBoost`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_chat_boost`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ChatBoostHandler


        async def boosted(client, update):
            print(update.boost.boost_id)


        app.add_handler(ChatBoostHandler(boosted))
        ```
    """
