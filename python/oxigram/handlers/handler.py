from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .._callables import is_async_callable

if TYPE_CHECKING:
    from ..client import Client


class Handler:
    """The base of every update handler: a callback and the filters it needs.

    Register a handler with :meth:`~oxigram.Client.add_handler`, or let an
    ``on_*`` decorator such as :attr:`~oxigram.Client.on_message` build and
    register it for you. Each subclass handles one kind of update and says
    what its callback receives. The client calls the callback with itself
    first, then the update.

    Args:
        callback: The function to call with each update that passes
            ``filters``. It may be a coroutine function; a plain function
            runs in the client's thread pool.
        filters: Only updates these filters pass reach ``callback``; every
            update when left out.

    Example:
        ```python
        from oxigram import filters
        from oxigram.handlers import MessageHandler


        async def hello(client, message):
            await message.reply_text("Hello!")


        app.add_handler(MessageHandler(hello, filters.command("hello")), group=1)
        ```
    """

    def __init__(self, callback: Callable, filters: Any | None = None) -> None:
        self.callback = callback
        self.filters = filters

    async def check(self, client: Client, update: Any) -> bool:
        """Check whether an update passes this handler's filters.

        Args:
            client: The client that received the update.
            update: The update to check.

        Returns:
            ``True`` when the update passes, or when the handler has no
            filters.
        """
        check: Any = self.filters
        if check is None or not callable(check):
            return True

        # re-alias as Any so the callable() narrowing doesn't erase awaitability
        call: Any = check
        if is_async_callable(call):
            return bool(await call(client, update))

        return bool(
            await client._require_loop().run_in_executor(client.executor, call, client, update)
        )
