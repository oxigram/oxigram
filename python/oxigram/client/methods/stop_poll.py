"""`Client.stop_poll` — close a poll."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ... import errors
from ...types import Poll

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def stop_poll(
    self: Client,
    chat_id: int | str,
    message_id: int,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> Poll:
    """Close a poll the account sent, optionally replacing the message's
    inline keyboard. Returns the final poll."""
    fetched: Any = await self.get_messages(chat_id, message_id)
    poll = fetched.poll if fetched is not None else None
    if poll is None or poll.id is None:
        raise errors.OxigramError(f"message {message_id} holds no poll")
    payload = await self._call(
        self._require_client().stop_poll,
        await self._resolve_chat_id(chat_id),
        message_id,
        int(poll.id),
        await self._reply_markup_json(reply_markup),
    )
    stopped = Poll._from_dict(json.loads(payload)) if payload else None
    if stopped is None:
        raise errors.OxigramError("Telegram's reply carried no poll")
    return stopped
