"""`Client.edit_message_live_location` — move a live location."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_message_live_location(
    self: Client,
    chat_id: int | str,
    message_id: int,
    latitude: float,
    longitude: float,
    *,
    live_period: int | None = None,
    heading: int | None = None,
    proximity_alert_radius: int | None = None,
    horizontal_accuracy: float | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    business_connection_id: str | None = None,
) -> Message:
    """Move a live location to a new point.

    Live locations are sent with :meth:`Client.send_location` and its
    ``live_period``; they can be moved until that period ends or
    :meth:`Client.stop_message_live_location` stops them. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the live location's message.
        latitude: The new point's latitude, in degrees.
        longitude: The new point's longitude, in degrees.
        live_period: A new period during which the location can be moved, in
            seconds from when it was sent: at most a day past the current one,
            or ``0x7FFFFFFF`` for as long as it isn't stopped. Left out, the
            period stays.
        heading: The direction it is heading, in degrees (1-360).
        proximity_alert_radius: Alert when another chat member gets this close,
            in meters (1-100000).
        horizontal_accuracy: How far the point may be from the true position,
            in meters (0-1500).
        reply_markup: A new inline keyboard. Left out, the keyboard is removed.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names
            it.

    Returns:
        The edited message.

    Example:
        ```python
        sent = await app.send_location(chat_id, 51.5007, -0.1246, live_period=900)
        await app.edit_message_live_location(chat_id, sent.id, 51.5010, -0.1240)
        ```
    """
    return await self._send(
        self._require_client().edit_message_live_location,
        chat_id,
        message_id,
        latitude,
        longitude,
        horizontal_accuracy,
        live_period,
        heading,
        proximity_alert_radius,
        await self._reply_markup(reply_markup),
        business_connection_id,
    )
