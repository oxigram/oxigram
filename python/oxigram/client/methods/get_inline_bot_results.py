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
    """Ask an inline bot for its results to ``query`` (user accounts only).
    Returns the raw ``messages.BotResults``, as Pyrogram does; send one with
    :meth:`send_inline_bot_result`.

    Raises:
        TimeoutError: the bot did not answer in time.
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
