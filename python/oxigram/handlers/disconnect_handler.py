from __future__ import annotations

from collections.abc import Callable

from .handler import Handler


class DisconnectHandler(Handler):
    """A handler called when the client disconnects.

    The callback is called as ``async def callback(client)`` once the client
    disconnects, when it stops; dropped connections are reconnected on their
    own and don't call it. A client keeps one disconnect handler: adding
    another replaces it, as in Pyrogram. If the callback fails, the error is
    logged.

    The decorator form is :attr:`~oxigram.Client.on_disconnect`.

    Args:
        callback: The function to call with the client. It may be a
            coroutine function or a plain function.

    Example:
        ```python
        from oxigram.handlers import DisconnectHandler


        async def disconnected(client):
            print("Disconnected")


        app.add_handler(DisconnectHandler(disconnected))
        ```
    """

    def __init__(self, callback: Callable) -> None:
        super().__init__(callback)
