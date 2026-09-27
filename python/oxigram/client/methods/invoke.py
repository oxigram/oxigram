"""`Client.invoke` — invoke a raw TL function object."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def invoke(self: Client, query: Any) -> Any:
    """Invoke a raw TL function object (``oxigram.raw.functions.…`` /
    ``pyrogram.raw.functions.…``) and return the parsed response object
    — the escape hatch for anything the typed surface does not cover.
    """
    from ... import raw as _raw

    if not hasattr(query, "write"):
        raise TypeError(f"invoke() expects a raw function object, got {type(query).__name__}")
    request = query.write()
    response_id, body = await self._call(self._require_client().raw_invoke, request)
    return _raw.read_object(response_id, body)
