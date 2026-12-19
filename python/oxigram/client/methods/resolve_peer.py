"""`Client.resolve_peer` — the InputPeer of a known peer id."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:
    from .. import Client


async def resolve_peer(self: Client, peer_id: int | str) -> Any:
    """The raw ``InputPeer*`` of a known peer, with its access hash, for
    :meth:`invoke` calls.

    ``peer_id`` is a marked chat id, a username or ``"me"``/``"self"``.
    Phone numbers raise :class:`PeerIdInvalid` (see ``_resolve_chat_id``).

    Raises:
        ConnectionError: the client is not started.
        PeerIdInvalid: the peer cannot be resolved (never seen,
            deleted account, wrong prefix).
    """
    from ... import raw as _raw

    self._require_client()

    if peer_id in ("self", "me"):
        return _raw.types.InputPeerSelf()

    resolved = await self._resolve_chat_id(peer_id)
    payload = json.loads(await self._call(self._require_client().resolve_peer, resolved))
    kind = payload.get("type")
    if kind == "user":
        return _raw.types.InputPeerUser(user_id=payload["id"], access_hash=payload["access_hash"])
    if kind == "chat":
        return _raw.types.InputPeerChat(chat_id=payload["id"])
    if kind == "channel":
        return _raw.types.InputPeerChannel(
            channel_id=payload["id"], access_hash=payload["access_hash"]
        )
    if kind == "self":
        return _raw.types.InputPeerSelf()
    raise errors.OxigramError(f"unrecognized peer type {kind!r}")
