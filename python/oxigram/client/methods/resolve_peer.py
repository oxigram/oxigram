"""`Client.resolve_peer` — the InputPeer of a known peer id."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:
    from .. import Client


async def resolve_peer(self: Client, peer_id: int | str) -> Any:
    """Get the InputPeer of a known peer id (Pyrogram's ``resolve_peer``).

    Intended for raw :meth:`invoke` calls: the returned object is a
    raw type (``raw.types.InputPeerUser`` / ``InputPeerChat`` /
    ``InputPeerChannel``) carrying the peer's access hash, ready to be
    passed into any raw function.

    ``peer_id`` can be a marked chat id (``int``), a username
    (``str``) or ``"me"``/``"self"``. Phone numbers are not supported:
    Pyrogram resolves those from its own session storage, which oxigram
    does not keep, so they raise :class:`PeerIdInvalid` — the same
    error Pyrogram raises for an unknown number.

    Raises:
        ConnectionError: the client is not started.
        PeerIdInvalid: the peer cannot be resolved (never seen,
            deleted account, wrong prefix).
    """
    from ... import raw as _raw

    self._require_client()

    if isinstance(peer_id, str):
        # Pyrogram's contract: the "self"/"me" strings are the
        # logged-in account.
        if peer_id in ("self", "me"):
            return _raw.types.InputPeerSelf()

        # Pyrogram's cleaning: @, + and whitespace stripped, then
        # lowercased. A digit string left over is a phone number;
        # those are resolved from Pyrogram's own session storage,
        # which oxigram does not keep, so the lookup misses the same
        # way Pyrogram's does for an unknown number.
        cleaned = re.sub(r"[@+\s]", "", peer_id.lower())
        try:
            int(cleaned)
        except ValueError:
            peer_id = cleaned  # a username — resolved below
        else:
            raise errors.PeerIdInvalid()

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
