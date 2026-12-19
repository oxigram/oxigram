from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .handler import Handler

if TYPE_CHECKING:
    from ..client import Client


class DeletedMessagesHandler(Handler):
    """Handler for messages deleted from a chat; the callback gets the list
    of (id-only) Messages. Use via ``Client.add_handler`` or the
    ``@Client.on_deleted_messages`` decorator."""

    async def check(self, client: Client, update: Any) -> bool:
        """The filters pass when any one of the deleted messages matches."""
        for message in update:
            if await super().check(client, message):
                return True
        return False
