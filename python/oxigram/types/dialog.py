"""`Dialog` — one conversation in the account's dialog list."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .chat import Chat
from .message import Message

if TYPE_CHECKING:
    from ..client import Client


class Dialog:
    """A dialog: a chat plus its place in the account's dialog list.

    Built by :meth:`~pyrogram.Client.get_dialogs` — the fields are
    Pyrogram's ``Dialog``: ``chat``, ``top_message`` (the last message in
    the dialog; ``None`` when the wire answers ``messageEmpty``), the
    unread counters, ``unread_mark`` and ``is_pinned``.
    """

    def __init__(
        self,
        chat: Chat | None = None,
        top_message: Message | None = None,
        unread_messages_count: int = 0,
        unread_mentions_count: int = 0,
        unread_mark: bool = False,
        is_pinned: bool = False,
        **_extra: Any,
    ) -> None:
        self.chat = chat
        self.top_message = top_message
        self.unread_messages_count = unread_messages_count
        self.unread_mentions_count = unread_mentions_count
        self.unread_mark = unread_mark
        self.is_pinned = is_pinned
        self._client: Client | None = None

    @classmethod
    async def _parse(cls, client: Client | None, data: dict[str, Any]) -> Dialog:
        """Build a Dialog from a schema dict, parsing (and caching) the
        top message like Pyrogram's `get_dialogs` parser does."""
        self = cls(
            chat=Chat._from_dict(data.get("chat")),
            unread_messages_count=data.get("unread_messages_count") or 0,
            unread_mentions_count=data.get("unread_mentions_count") or 0,
            unread_mark=bool(data.get("unread_mark")),
            is_pinned=bool(data.get("is_pinned")),
        )
        if self.chat is not None and client is not None:
            self.chat._bind(client)
        top = data.get("top_message")
        if isinstance(top, dict):
            self.top_message = await Message._parse(client, top, replies=0)
        self._client = client
        return self

    # -- client binding ------------------------------------------------------

    @property
    def client(self) -> Client:
        """The client this dialog was received by."""
        if self._client is None:
            raise ConnectionError("this Dialog is not bound to a client")
        return self._client

    def __repr__(self) -> str:
        top_id = self.top_message.id if self.top_message is not None else None
        return f"Dialog(chat={self.chat!r}, top_message_id={top_id!r})"
