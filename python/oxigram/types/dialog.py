"""`Dialog` — one conversation in the account's dialog list."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .chat import Chat
from .message import Message
from .object import Object

if TYPE_CHECKING:
    from ..client import Client


class Dialog(Object):
    """A conversation in the account's dialog list: the chat and its state there.

    Yielded by :meth:`Client.get_dialogs`, with the same fields as
    Pyrogram's ``Dialog``. The chat is bound to the client.

    Attributes:
        chat (Chat): The chat the dialog is with.
        top_message (Message): The last message in the dialog. ``None`` when
            Telegram reports no message there.
        unread_messages_count (int): How many messages are unread.
        unread_mentions_count (int): How many unread messages mention the
            account.
        unread_mark (bool): Whether the dialog was marked as unread by hand
            (see :meth:`Client.mark_chat_unread`).
        is_pinned (bool): Whether the dialog is pinned to the top of the
            list.
    """

    def __init__(
        self,
        chat: Chat | None = None,
        top_message: Message | None = None,
        unread_messages_count: int = 0,
        unread_mentions_count: int = 0,
        unread_mark: bool = False,
        is_pinned: bool = False,
        *,
        client: Client | None = None,
        **_extra: Any,
    ) -> None:
        self.chat = chat
        self.top_message = top_message
        self.unread_messages_count = unread_messages_count
        self.unread_mentions_count = unread_mentions_count
        self.unread_mark = unread_mark
        self.is_pinned = is_pinned
        self._client: Client | None = None
        if client is not None:
            self.bind(client)

    @classmethod
    async def _parse(cls, client: Client | None, data: dict[str, Any]) -> Dialog:
        """Build a Dialog from a schema dict, parsing (and caching) its top
        message."""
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
        """The client this dialog was received by.

        Raises ``ConnectionError`` when the dialog isn't bound to a client.
        """
        if self._client is None:
            raise ConnectionError("this Dialog is not bound to a client")
        return self._client

    def __repr__(self) -> str:
        top_id = self.top_message.id if self.top_message is not None else None
        return f"Dialog(chat={self.chat!r}, top_message_id={top_id!r})"
