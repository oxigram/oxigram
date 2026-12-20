"""`Client.stop_poll` — close a poll."""

from __future__ import annotations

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
    """Close a poll, so no one can vote in it anymore.

    Only a poll you sent can be closed.

    Args:
        chat_id: The chat the poll is in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message that holds the poll.
        reply_markup: A new inline keyboard for the poll's message.

    Returns:
        The closed poll, with its final results.

    Raises:
        oxigram.errors.OxigramError: When the message holds no poll, or
            Telegram's reply carries none.

    Example:
        ```python
        poll = await app.stop_poll(chat_id, message.id)
        ```
    """
    fetched: Any = await self.get_messages(chat_id, message_id)
    poll = fetched.poll if fetched is not None else None
    if poll is None or poll.id is None:
        raise errors.OxigramError(f"message {message_id} holds no poll")
    payload = await self._call(
        self._require_client().stop_poll,
        await self._resolve_chat_id(chat_id),
        message_id,
        int(poll.id),
        await self._reply_markup(reply_markup),
    )
    stopped = Poll._from_dict(payload) if payload else None
    if stopped is None:
        raise errors.OxigramError("Telegram's reply carried no poll")
    return stopped
