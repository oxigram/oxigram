"""`Client.resolve_peer` — the InputPeer of a known peer id."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:
    from .. import Client


async def resolve_peer(self: Client, peer_id: int | str) -> Any:
    """Get the raw input peer of a chat or user, for raw API calls.

    Raw functions called with :meth:`Client.invoke` identify chats and users by
    an ``InputPeer`` object, which carries the access hash Telegram requires.
    The peer must be known to the client: seen in an update or a reply before,
    or resolvable by its username.

    Args:
        peer_id: The chat or user: a numeric id (``-100``-prefixed for
            supergroups and channels, negative for basic groups), a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for yourself.
            Phone numbers aren't supported.

    Returns:
        A raw ``InputPeerUser``, ``InputPeerChat`` (a basic group),
        ``InputPeerChannel`` (a supergroup or channel), or ``InputPeerSelf``
        for yourself.

    Raises:
        ConnectionError: When the client isn't started.
        PeerIdInvalid: When the peer can't be resolved (never
            seen, a deleted account, a wrong id prefix) or ``peer_id`` is a phone
            number.
        UsernameNotOccupied: When no chat has the username.

    Example:
        ```python
        from oxigram import raw

        peer = await app.resolve_peer(chat_id)
        await app.invoke(
            raw.functions.messages.SetTyping(peer=peer, action=raw.types.SendMessageTypingAction())
        )
        ```
    """
    from ... import raw as _raw

    self._require_client()

    if peer_id in ("self", "me"):
        return _raw.types.InputPeerSelf()

    resolved = await self._resolve_chat_id(peer_id)
    payload = await self._call(self._require_client().resolve_peer, resolved)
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
