"""`Client.get_chat` — up to date information about a chat."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, cast

from ... import errors
from ...types import Chat, ChatPreview

if TYPE_CHECKING:
    from ...types import Message
    from .. import Client


async def get_chat(self: Client, chat_id: int | str) -> Chat | ChatPreview:
    """Get up to date information about a chat.

    The core fetches the full chat and the pinned message's id; the pinned
    message itself is then fetched with ``get_messages``. The returned Chat
    (and its linked chat, if any) is bound to this client.

    ``chat_id`` may also be an invite link: the chat it leads to, or a
    :class:`ChatPreview` when the account has not joined it.
    """
    match = self.INVITE_LINK_RE.match(str(chat_id))
    if match:
        invite = json.loads(
            await self._call(self._require_client().check_chat_invite, match.group(1))
        )
        if "preview" in invite:
            return ChatPreview(**invite["preview"])
        chat_id = invite["chat_id"]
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
