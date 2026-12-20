from __future__ import annotations

from .handler import Handler


class RemovedChatBoostHandler(Handler):
    """A handler for boosts removed from a chat the bot administers.

    The callback is called as ``async def callback(client, update)`` with
    a :class:`~oxigram.types.ChatBoostRemoved` naming the chat, the boost
    and where it came from.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_removed_chat_boost`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import RemovedChatBoostHandler


        async def unboosted(client, update):
            print(update.boost_id, update.remove_date)


        app.add_handler(RemovedChatBoostHandler(unboosted))
        ```
    """
