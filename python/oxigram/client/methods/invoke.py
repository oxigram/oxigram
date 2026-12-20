"""`Client.invoke` — invoke a raw TL function object."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)

MAX_RETRIES = 10
WAIT_TIMEOUT = 15
RETRY_DELAY = 0.5


async def invoke(
    self: Client,
    query: Any,
    retries: int = MAX_RETRIES,
    timeout: float = WAIT_TIMEOUT,
    sleep_threshold: float | None = None,
) -> Any:
    """Call a raw Telegram API function.

    The escape hatch for anything the typed methods don't cover: build a
    function object from ``oxigram.raw.functions`` (``pyrogram.raw.functions``
    through the shim) and get Telegram's answer back as raw objects from
    ``oxigram.raw.types``. Peers for raw arguments come from
    :meth:`Client.resolve_peer`, uploaded files from :meth:`Client.save_file`.

    As in Pyrogram, a flood wait of up to ``sleep_threshold`` seconds is slept
    through and the request sent again, while a longer one is raised as
    :class:`~oxigram.errors.FloodWait`. A request that times out, loses its
    connection or meets a Telegram server error (500 or 503) is sent again, up
    to ``retries`` times. The users and chats in the answer are remembered, so
    those peers can be used by id afterwards.

    Args:
        query: The raw function object to call, such as
            ``raw.functions.updates.GetState()``.
        retries: How many times to resend the request after a timeout, a lost
            connection or a server error before raising it.
        timeout: How many seconds to wait for each answer.
        sleep_threshold: The longest flood wait, in seconds, to sleep through
            instead of raising. Defaults to the client's ``sleep_threshold``.

    Returns:
        Telegram's answer, as the raw object the function returns.

    Raises:
        TypeError: When ``query`` isn't a raw function object.
        TimeoutError: When no answer arrives within ``timeout`` seconds, after
            ``retries`` retries.

    Example:
        ```python
        from oxigram import raw

        state = await app.invoke(raw.functions.updates.GetState())
        print(state.pts, state.date)
        ```
    """
    from ... import raw as _raw

    if not hasattr(query, "write"):
        raise TypeError(f"invoke() expects a raw function object, got {type(query).__name__}")
    client = self._require_client()
    if sleep_threshold is None:
        sleep_threshold = self.sleep_threshold
    request = query.write()
    name = getattr(query, "QUALNAME", type(query).__name__)

    while True:
        try:
            try:
                response_id, body = await asyncio.wait_for(
                    self._call(client.raw_invoke, request), timeout
                )
            except TimeoutError:
                # asyncio's is not the builtin (an OSError) before Python 3.11
                raise TimeoutError("Request timed out") from None
            result = _raw.read_object(response_id, body)
            await _cache_peers(self, result)
            return result
        except errors.FloodWait as e:
            amount = e.value if isinstance(e.value, int) else 0
            if amount > sleep_threshold >= 0:
                raise
            log.warning(
                '[%s] Waiting for %s seconds before continuing (required by "%s")',
                self.name,
                amount,
                name,
            )
            await asyncio.sleep(amount)
        except (OSError, errors.InternalServerError, errors.ServiceUnavailable) as e:
            if retries <= 0:
                raise
            retries -= 1
            log.warning('[%s] Retrying "%s" due to: %s', self.name, name, e)
            await asyncio.sleep(RETRY_DELAY)


async def _cache_peers(client: Client, result: Any) -> None:
    """Hand the response's ``users`` and ``chats`` (raw ``User``/``Chat``
    objects; some constructors use the names for plain ids) to the core's
    peer cache."""

    def serialized(field: str) -> list[bytes]:
        items = getattr(result, field, None)
        if not isinstance(items, list):
            return []
        return [item.write() for item in items if hasattr(item, "write")]

    users, chats = serialized("users"), serialized("chats")
    if users or chats:
        await client._call(client._require_client().ingest_raw_peers, users, chats)
