"""`Client.copy_messages` — copy several messages at once, without the
forward header."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING, overload

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


@overload
async def copy_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int,
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    remove_caption: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> Message: ...


@overload
async def copy_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    remove_caption: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> list[Message]: ...


async def copy_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int | Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    remove_caption: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> Message | list[Message]:
    """Copy several messages at once, without the forward header.

    Telegram copies them in one request, as :meth:`Client.forward_messages`
    forwards them, and albums stay albums. Service messages, paid media,
    giveaways and invoices can't be copied. Unlike
    :meth:`Client.copy_message`, the messages can't be changed on the way.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send the copies to: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        from_chat_id: The chat the messages are in, in the same forms as
            ``chat_id``.
        message_ids: The id of a message, or an iterable of ids, to copy.
        disable_notification: Deliver the messages silently: recipients get a
            notification with no sound.
        schedule_date: When to send the messages, instead of now. Telegram
            holds them in the chat's scheduled messages until then.
        protect_content: Keep the messages from being forwarded or saved.
        message_thread_id: The forum topic to send to, by the id of its first
            message.
        remove_caption: Copy media without their captions.
        allow_paid_broadcast: Pay to send the messages past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the messages, in
            total, in a chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to
            send to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.

    Returns:
        The copy when ``message_ids`` is a single id, otherwise the list of
        copies.

    Example:
        ```python
        await app.copy_messages("me", chat_id, [1, 2, 3])

        # an album, without its captions
        await app.copy_messages("me", chat_id, [10, 11, 12], remove_caption=True)
        ```
    """
    single = isinstance(message_ids, int)
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    to_chat = await self._resolve_chat_id(chat_id)
    from_chat = await self._resolve_chat_id(from_chat_id)
    payload = await self._call(
        self._require_client().forward_messages,
        to_chat,
        from_chat,
        ids,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        message_thread_id,
        await self._send_options(
            None,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
        ),
        drop_author=True,
        drop_media_captions=bool(remove_caption),
    )
    messages = [await Message._parse(self, data) for data in payload]
    return messages[0] if single else messages
