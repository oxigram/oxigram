from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .handler import Handler

if TYPE_CHECKING:
    from ..client import Client


class DeletedMessagesHandler(Handler):
    """A handler for deleted messages.

    The callback is called as ``async def callback(client, messages)`` with
    a list of :class:`~oxigram.types.Message` objects that carry only their
    ``id`` (and their ``chat`` in channels and supergroups; elsewhere
    Telegram doesn't say which chat they were in). The filters pass when any
    one of the messages passes them.

    The decorator form is :attr:`~oxigram.Client.on_deleted_messages`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import DeletedMessagesHandler


        async def deleted(client, messages):
            print([m.id for m in messages])


        app.add_handler(DeletedMessagesHandler(deleted))
        ```
    """

    async def check(self, client: Client, update: Any) -> bool:
        """Check whether any one of the deleted messages passes the filters.

        Args:
            client: The client that received the update.
            update: The deleted messages.

        Returns:
            ``True`` when at least one message passes, or when the handler
            has no filters.
        """
        for message in update:
            if await super().check(client, message):
                return True
        return False
