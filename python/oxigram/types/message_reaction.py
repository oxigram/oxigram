"""Changes to the reactions on a message, as bots receive them (past
Pyrogram 2.0.106)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .chat import Chat
from .service import Reaction
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


def _chat(client: Client | None, data: Any) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


class MessageReactionUpdated(Update):
    """A change to the reactions someone left on a message.

    Bots that administer the chat receive these, through
    :class:`~oxigram.handlers.MessageReactionUpdatedHandler`
    (``@app.on_message_reaction()``). New in oxigram, past Pyrogram
    2.0.106.

    Attributes:
        chat (Chat): The chat the message is in, bound to the client.
        message_id (int): The id of the message.
        date (datetime): When the reactions changed.
        user (User): The user who changed their reactions. ``None`` when an
            anonymous administrator did; see ``actor_chat``.
        actor_chat (Chat): The chat an anonymous administrator reacted on
            behalf of.
        old_reaction (list[Reaction]): Every reaction they had left before
            the change.
        new_reaction (list[Reaction]): Every reaction they have left after
            the change.
    """

    def __init__(
        self,
        *,
        chat: Chat | None,
        message_id: int,
        date: datetime | None = None,
        user: User | None = None,
        actor_chat: Chat | None = None,
        old_reaction: list[Reaction] | None = None,
        new_reaction: list[Reaction] | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.chat = chat
        self.message_id = message_id
        self.date = date
        self.user = user
        self.actor_chat = actor_chat
        self.old_reaction = old_reaction or []
        self.new_reaction = new_reaction or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> MessageReactionUpdated:
        return cls(
            chat=_chat(client, data.get("chat")),
            message_id=data["message_id"],
            date=timestamp_to_datetime(data.get("date")),
            user=User._parse(client, data.get("user")),
            actor_chat=_chat(client, data.get("actor_chat")),
            old_reaction=[Reaction(**item) for item in data.get("old_reaction") or []],
            new_reaction=[Reaction(**item) for item in data.get("new_reaction") or []],
            client=client,
        )


class MessageReactionCountUpdated(Update):
    """A change to the anonymous reactions on a channel post.

    Received through
    :class:`~oxigram.handlers.MessageReactionCountUpdatedHandler`
    (``@app.on_message_reaction_count()``). New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The channel, bound to the client.
        message_id (int): The id of the post.
        date (datetime): When the reactions changed.
        reactions (list[Reaction]): Every reaction on the post, each with its
            new ``count``.
    """

    def __init__(
        self,
        *,
        chat: Chat | None,
        message_id: int,
        date: datetime | None = None,
        reactions: list[Reaction] | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.chat = chat
        self.message_id = message_id
        self.date = date
        self.reactions = reactions or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> MessageReactionCountUpdated:
        return cls(
            chat=_chat(client, data.get("chat")),
            message_id=data["message_id"],
            date=timestamp_to_datetime(data.get("date")),
            reactions=[Reaction(**item) for item in data.get("reactions") or []],
            client=client,
        )
