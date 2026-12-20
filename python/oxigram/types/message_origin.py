"""Where a message came from, past Pyrogram 2.0.106: `MessageOrigin` and
its kinds."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import MessageOriginType
from ..utils import timestamp_to_datetime
from .chat import Chat
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class MessageOrigin(Object):
    """Where a message originally came from: who sent it, and when.

    A forwarded message carries its origin in ``Message.forward_origin``, and
    a reply to a message in another chat carries the replied-to message's in
    ``Message.external_reply.origin``. It is one of
    :class:`~oxigram.types.MessageOriginUser`,
    :class:`~oxigram.types.MessageOriginHiddenUser`,
    :class:`~oxigram.types.MessageOriginChat` and
    :class:`~oxigram.types.MessageOriginChannel`. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        type (MessageOriginType): Which kind of origin this is.
        date (datetime): When the original message was sent, in local time.

    Example:
        ```python
        from oxigram.enums import MessageOriginType

        origin = message.forward_origin
        if origin and origin.type is MessageOriginType.CHANNEL:
            print(origin.chat.title, origin.message_id)
        ```
    """

    def __init__(self, *, type: MessageOriginType, date: datetime | None = None) -> None:
        self.type = type
        self.date = date

    @staticmethod
    def _from_dict(client: Client | None, data: dict[str, Any] | None) -> MessageOrigin | None:
        if not data:
            return None
        date = timestamp_to_datetime(data.get("date"))
        kind = data.get("type")
        if kind == "user":
            sender_user = User._parse(client, data.get("sender_user"))
            if sender_user is None:
                return None
            return MessageOriginUser(date=date, sender_user=sender_user)
        if kind == "hidden_user":
            return MessageOriginHiddenUser(
                date=date, sender_user_name=data.get("sender_user_name") or ""
            )
        if kind == "chat":
            sender_chat = Chat._from_dict(data.get("sender_chat"))
            if sender_chat is None:
                return None
            if client is not None:
                sender_chat._bind(client)
            return MessageOriginChat(
                date=date,
                sender_chat=sender_chat,
                author_signature=data.get("author_signature"),
            )
        if kind == "channel":
            chat = Chat._from_dict(data.get("chat"))
            if chat is None:
                return None
            if client is not None:
                chat._bind(client)
            return MessageOriginChannel(
                date=date,
                chat=chat,
                message_id=data.get("message_id") or 0,
                author_signature=data.get("author_signature"),
            )
        return None


class MessageOriginUser(MessageOrigin):
    """A message originally sent by a user who allows linking to their account.

    Attributes:
        type (MessageOriginType): Always
            :attr:`~oxigram.enums.MessageOriginType.USER`.
        date (datetime): When the original message was sent, in local time.
        sender_user (User): The user who sent it.
    """

    def __init__(self, *, date: datetime | None = None, sender_user: User) -> None:
        super().__init__(type=MessageOriginType.USER, date=date)
        self.sender_user = sender_user


class MessageOriginHiddenUser(MessageOrigin):
    """A message originally sent by a user who hides their account in forwards.

    Attributes:
        type (MessageOriginType): Always
            :attr:`~oxigram.enums.MessageOriginType.HIDDEN_USER`.
        date (datetime): When the original message was sent, in local time.
        sender_user_name (str): The name the user is shown with.
    """

    def __init__(self, *, date: datetime | None = None, sender_user_name: str) -> None:
        super().__init__(type=MessageOriginType.HIDDEN_USER, date=date)
        self.sender_user_name = sender_user_name


class MessageOriginChat(MessageOrigin):
    """A message originally sent on behalf of a group, by an anonymous admin.

    Attributes:
        type (MessageOriginType): Always
            :attr:`~oxigram.enums.MessageOriginType.CHAT`.
        date (datetime): When the original message was sent, in local time.
        sender_chat (Chat): The group the message was sent on behalf of.
        author_signature (str): The admin's custom title, if the message was
            signed with one. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        date: datetime | None = None,
        sender_chat: Chat,
        author_signature: str | None = None,
    ) -> None:
        super().__init__(type=MessageOriginType.CHAT, date=date)
        self.sender_chat = sender_chat
        self.author_signature = author_signature


class MessageOriginChannel(MessageOrigin):
    """A message originally posted in a channel.

    Attributes:
        type (MessageOriginType): Always
            :attr:`~oxigram.enums.MessageOriginType.CHANNEL`.
        date (datetime): When the original post was sent, in local time.
        chat (Chat): The channel.
        message_id (int): The post's id in the channel.
        author_signature (str): The signature of the post's author, if it has
            one. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        date: datetime | None = None,
        chat: Chat,
        message_id: int,
        author_signature: str | None = None,
    ) -> None:
        super().__init__(type=MessageOriginType.CHANNEL, date=date)
        self.chat = chat
        self.message_id = message_id
        self.author_signature = author_signature
