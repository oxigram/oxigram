"""`Client.get_inline_bot_results` — ask an inline bot for results."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def get_inline_bot_results(
    self: Client,
    bot: int | str,
    query: str = "",
    offset: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
) -> Any:
    """Ask an inline bot for its results to a query.

    For user accounts. This is what typing ``@bot query`` in a chat does; send
    one of the results with :meth:`Client.send_inline_bot_result`. The request
    is sent once and not retried if the bot is late.

    Args:
        bot: The inline bot: a numeric user id or a username (with or without
            ``@``).
        query: The query, as if typed after the bot's username.
        offset: Which page of results to get: the ``next_offset`` of a previous
            reply. Empty, the default, gets the first page.
        latitude: Your latitude, for bots that ask for your location. Sent only
            together with ``longitude``.
        longitude: Your longitude, for bots that ask for your location. Sent only
            together with ``latitude``.

    Returns:
        The bot's answer as Telegram's raw ``messages.BotResults``, as Pyrogram
        returns it: its ``query_id`` and its ``results``, each with an ``id``.

    Raises:
        TimeoutError: When the bot doesn't answer in time.

    Example:
        ```python
        results = await app.get_inline_bot_results("gif", "cats")

        await app.send_inline_bot_result(
            "me", results.query_id, results.results[0].id
        )
        ```
    """
    from ... import errors, raw

    geo_point = (
        raw.types.InputGeoPoint(lat=latitude, long=longitude)
        if latitude is not None and longitude is not None
        else None
    )
    try:
        return await self.invoke(
            raw.functions.messages.GetInlineBotResults(
                bot=await self.resolve_peer(bot),
                peer=raw.types.InputPeerSelf(),
                query=query,
                offset=offset,
                geo_point=geo_point,
            ),
            retries=0,  # a late bot is not worth asking again
        )
    except errors.RPCError as e:
        # Telegram answers -503 "Timeout" when the bot is late.
        if e.ID == "BOT_RESPONSE_TIMEOUT" or e.CODE == 503:
            raise TimeoutError("The inline bot didn't answer in time") from None
        raise
