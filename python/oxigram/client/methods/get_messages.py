"""`Client.get_messages` — fetch messages by id, resolving their replies."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, overload

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


@overload
async def get_messages(
    self: Client,
    chat_id: int | str,
    message_ids: None = None,
    reply_to_message_ids: int = ...,
    replies: int = 1,
) -> Message | None: ...


@overload
async def get_messages(
    self: Client,
    chat_id: int | str,
    message_ids: int | Iterable[int] | None = None,
    reply_to_message_ids: int | Iterable[int] | None = None,
    replies: int = 1,
) -> Message | list[Message] | None: ...


async def get_messages(
    self: Client,
    chat_id: int | str,
    message_ids: int | Iterable[int] | None = None,
    reply_to_message_ids: int | Iterable[int] | None = None,
    replies: int = 1,
) -> Message | list[Message] | None:
    """Get one or more messages of a chat by id.

    Pass ``message_ids`` to get those messages, or ``reply_to_message_ids`` to
    get the messages *those ids reply to*. The messages each returned message
    replies to are fetched too and set as its
    :attr:`~oxigram.types.Message.reply_to_message`, as deep as ``replies``
    says. Deleted messages come back with ``empty`` set to ``True``.

    Args:
        chat_id: The chat the messages are in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        message_ids: The id of a message, or an iterable of ids, to get. Takes
            precedence over ``reply_to_message_ids``; an empty iterable counts as
            not given.
        reply_to_message_ids: The id of a message, or an iterable of ids, whose
            replied-to messages to get.
        replies: How many levels of replies to fetch: ``0`` fetches none,
            ``1``, the default, the message each one replies to, and a negative
            value follows the whole chain.

    Returns:
        A single message when one id is given (``None`` if Telegram returns
        nothing for it), otherwise a list of messages.

    Raises:
        ValueError: When neither ``message_ids`` nor ``reply_to_message_ids``
            is given.

    Example:
        ```python
        message = await app.get_messages(chat_id, 123)

        messages = await app.get_messages(chat_id, [123, 124, 125])

        # The message 123 replies to
        original = await app.get_messages(chat_id, reply_to_message_ids=123)
        ```
    """
    # message_ids wins; an empty one falls through to the reply form.
    ids: int | Iterable[int] | None
    reply_lookup: bool
    if message_ids:
        ids, reply_lookup = message_ids, False
    elif reply_to_message_ids:
        ids, reply_lookup = reply_to_message_ids, True
    else:
        raise ValueError("No argument supplied. Either pass message_ids or reply_to_message_ids")

    if isinstance(ids, int):
        single, id_list = True, [ids]
    else:
        single, id_list = False, list(ids)
    if replies < 0:
        replies = (1 << 31) - 1

    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().get_messages,
        resolved,
        None if reply_lookup else id_list,
        id_list if reply_lookup else None,
    )
    messages = [await Message._parse(self, m, replies=0) for m in payload]

    if replies:
        # One batched request for every message that is itself a reply (by
        # its own id, the `InputMessageReplyTo` lookup); the results pair
        # back by id. Each level recurses with `replies - 1`.
        replying_ids = [
            m.id
            for m in messages
            if m.id is not None and m.reply_to_message_id is not None and not m.empty
        ]
        if replying_ids:
            fetched: Any = await self.get_messages(
                resolved, reply_to_message_ids=replying_ids, replies=replies - 1
            )
            if isinstance(fetched, list):
                fetched_list = fetched
            else:
                fetched_list = [] if fetched is None else [fetched]
            by_id = {m.id: m for m in fetched_list if m.id is not None}
            for m in messages:
                reply = (
                    by_id.get(m.reply_to_message_id) if m.reply_to_message_id is not None else None
                )
                if reply is not None:
                    m.reply_to_message = reply

    if not single:
        return messages
    return messages[0] if messages else None
