"""`Client.forward_messages` — forward messages to another chat."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING, overload

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import SuggestedPostParameters
    from .. import Client


@overload
async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int,
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    message_effect_id: int | None = None,
    video_start_timestamp: int | None = None,
) -> Message: ...


@overload
async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    message_effect_id: int | None = None,
    video_start_timestamp: int | None = None,
) -> list[Message]: ...


async def forward_messages(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_ids: int | Iterable[int],
    disable_notification: bool | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    message_effect_id: int | None = None,
    video_start_timestamp: int | None = None,
) -> Message | list[Message]:
    """Forward messages from one chat to another.

    The forwarded messages keep the forward header that names where they came
    from; :meth:`Client.copy_message` sends a copy without it.

    Args:
        chat_id: The chat to forward to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        from_chat_id: The chat to forward from, in the same forms as ``chat_id``.
        message_ids: The id of a message, or an iterable of ids, to forward.
        disable_notification: Deliver the messages silently: recipients get a
            notification with no sound.
        schedule_date: When to send the messages, instead of now. Telegram
            holds them in the chat's scheduled messages until then.
        protect_content: Keep the messages from being forwarded or saved.
        message_thread_id: The forum topic to send to, by the id of its first
            message.
        allow_paid_broadcast: Pay to send the messages past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the messages, in
            total, in a chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to
            forward to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.
        suggested_post_parameters: Forward the message as a post suggested to the
            channel, on these terms; in a channel's direct messages chat only.
        message_effect_id: The id of a message effect (an animation played when the
            message is shown), in private chats only.
        video_start_timestamp: Where a forwarded video starts playing, in seconds from
            its beginning.

    Returns:
        The forwarded message when ``message_ids`` is a single id, otherwise
        the list of forwarded messages.

    Example:
        ```python
        await app.forward_messages("me", chat_id, message.id)

        # Several messages at once
        await app.forward_messages("me", chat_id, [1, 2, 3])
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
            suggested_post_parameters=suggested_post_parameters,
            message_effect_id=message_effect_id,
        ),
        video_start_timestamp,
    )
    messages = [await Message._parse(self, data) for data in payload]
    return messages[0] if single else messages
