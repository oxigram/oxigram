"""`Client.get_chat` — up to date information about a chat."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, cast

from ... import errors
from ...types import Chat

if TYPE_CHECKING:
    from ...types import Message
    from .. import Client


async def get_chat(self: Client, chat_id: int | str) -> Chat:
    """Get up to date information about a chat.

    The core fetches the full chat (Pyrogram's per-peer-kind raw calls)
    and returns the chat JSON with the pinned message's id; the message
    itself is then fetched over the wire, exactly Pyrogram's second
    ``get_messages`` call. The returned Chat (and its linked chat, if
    any) is bound to this client, so the bound methods work.
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_chat, resolved)
    data: dict[str, Any] = json.loads(payload)
    pinned_message_id: int | None = data.pop("pinned_message_id", None)
    chat = Chat._from_dict(data)
    if chat is None:
        raise errors.OxigramError(f"the native core returned no chat for id {resolved}")
    if pinned_message_id:
        chat.pinned_message = cast(
            "Message | None", await self.get_messages(resolved, pinned_message_id)
        )
    if chat.linked_chat is not None:
        chat.linked_chat._bind(self)
    return chat._bind(self)
