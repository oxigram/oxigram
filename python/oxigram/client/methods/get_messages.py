"""`Client.get_messages` — fetch messages by id, resolving their replies."""

from __future__ import annotations

import json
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
    """Get one or more messages from a chat by message id.

    Pyrogram's contract: a single id returns one Message (or ``None`` when
    the chat has no such message), an iterable returns a list; passing
    ``reply_to_message_ids`` fetches the messages *those ids reply to*
    (this is what resolves ``Message.reply_to_message``); ``replies``
    chains further — ``0`` skips the reply fetch, ``-1`` follows the whole
    chain (default ``1``, Pyrogram's one level).

    Deleted messages come back with ``empty=True``, like Pyrogram's
    ``MessageEmpty``.
    """
    # Pyrogram's argument triage: message_ids wins; an empty iterable
    # leaves the reply form, and neither is a ValueError.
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
    messages = [await Message._parse(self, m, replies=0) for m in json.loads(payload)]

    if replies:
        # The reply fetch is batched, like Pyrogram's `parse_messages`: one
        # request carries every message that is itself a reply (by its own
        # id, the `InputMessageReplyTo` lookup), and the results pair back
        # onto the messages by id. Each recursion level costs `replies - 1`,
        # so the chain unwinds exactly as deep as asked.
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
