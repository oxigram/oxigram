from __future__ import annotations

from .handler import Handler


class ChatJoinRequestHandler(Handler):
    """A handler for requests to join a chat the bot administers.

    The callback is called as ``async def callback(client, request)`` with a
    :class:`~oxigram.types.ChatJoinRequest`.

    The decorator form is :attr:`~oxigram.Client.on_chat_join_request`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ChatJoinRequestHandler


        async def join_request(client, request):
            await request.approve()


        app.add_handler(ChatJoinRequestHandler(join_request))
        ```
    """
