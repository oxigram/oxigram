"""Chat boosts as bots see them (past Pyrogram 2.0.106): `ChatBoost` and
its `ChatBoostSource*` kinds, the `ChatBoostUpdated` and
`ChatBoostRemoved` updates, and `UserChatBoosts`."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .chat import Chat
from .object import Object
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class ChatBoostSource(Object):
    """Where a chat boost came from: one of
    :class:`~oxigram.types.ChatBoostSourcePremium`,
    :class:`~oxigram.types.ChatBoostSourceGiftCode` and
    :class:`~oxigram.types.ChatBoostSourceGiveaway`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): The kind of source: ``"premium"``, ``"gift_code"`` or
            ``"giveaway"``.
    """

    def __init__(self, *, source: str) -> None:
        self.source = source

    @staticmethod
    def _parse(client: Client | None, data: dict[str, Any] | None) -> ChatBoostSource | None:
        if not data:
            return None
        user = User._parse(client, data.get("user"))
        kind = data.get("source")
        if kind == "giveaway":
            return ChatBoostSourceGiveaway(
                giveaway_message_id=data.get("giveaway_message_id") or 0,
                user=user,
                prize_star_count=data.get("prize_star_count"),
                is_unclaimed=bool(data.get("is_unclaimed")),
            )
        if kind == "gift_code":
            return ChatBoostSourceGiftCode(user=user)
        return ChatBoostSourcePremium(user=user)


class ChatBoostSourcePremium(ChatBoostSource):
    """A boost from a user's Telegram Premium subscription, their own or one
    gifted to them.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"premium"``.
        user (User): The user who boosted the chat.
    """

    def __init__(self, *, user: User | None) -> None:
        super().__init__(source="premium")
        self.user = user


class ChatBoostSourceGiftCode(ChatBoostSource):
    """A boost from a Telegram Premium gift code the chat created; each code
    boosts the chat 4 times while its subscription lasts.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"gift_code"``.
        user (User): The user the gift code was made for.
    """

    def __init__(self, *, user: User | None) -> None:
        super().__init__(source="gift_code")
        self.user = user


class ChatBoostSourceGiveaway(ChatBoostSource):
    """A boost from a Telegram Premium or Telegram Star giveaway the chat
    held.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        source (str): Always ``"giveaway"``.
        giveaway_message_id (int): The id of the giveaway message in the chat
            (it may be deleted already); ``0`` when it isn't sent yet.
        user (User): The user who won the prize, for Telegram Premium
            giveaways. ``None`` otherwise.
        prize_star_count (int): The Telegram Stars split between the winners,
            for Telegram Star giveaways. ``None`` otherwise.
        is_unclaimed (bool): Whether the giveaway ended with no winner for
            this prize.
    """

    def __init__(
        self,
        *,
        giveaway_message_id: int,
        user: User | None = None,
        prize_star_count: int | None = None,
        is_unclaimed: bool = False,
    ) -> None:
        super().__init__(source="giveaway")
        self.giveaway_message_id = giveaway_message_id
        self.user = user
        self.prize_star_count = prize_star_count
        self.is_unclaimed = is_unclaimed


class ChatBoost(Object):
    """A boost a chat received.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        boost_id (str): The boost's unique id.
        add_date (datetime): When the chat was boosted, in local time.
        expiration_date (datetime): When the boost expires unless the
            booster's Telegram Premium subscription is renewed, in local time.
        source (ChatBoostSource): Where the boost came from.
    """

    def __init__(
        self,
        *,
        boost_id: str,
        add_date: datetime | None = None,
        expiration_date: datetime | None = None,
        source: ChatBoostSource | None = None,
    ) -> None:
        self.boost_id = boost_id
        self.add_date = add_date
        self.expiration_date = expiration_date
        self.source = source

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ChatBoost:
        return cls(
            boost_id=data["boost_id"],
            add_date=timestamp_to_datetime(data.get("add_date")),
            expiration_date=timestamp_to_datetime(data.get("expiration_date")),
            source=ChatBoostSource._parse(client, data.get("source")),
        )


def _chat(client: Client | None, data: Any) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


class ChatBoostUpdated(Update):
    """A boost was added to a chat the bot administers, or changed.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The boosted chat.
        boost (ChatBoost): The boost.
    """

    def __init__(
        self, *, chat: Chat | None, boost: ChatBoost, client: Client | None = None
    ) -> None:
        self._client = client
        self.chat = chat
        self.boost = boost

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ChatBoostUpdated:
        return cls(
            chat=_chat(client, data.get("chat")),
            boost=ChatBoost._parse(client, data["boost"]),
            client=client,
        )


class ChatBoostRemoved(Update):
    """A boost was removed from a chat the bot administers.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The chat that was boosted.
        boost_id (str): The removed boost's unique id.
        remove_date (datetime): When the boost was removed, in local time.
        source (ChatBoostSource): Where the removed boost came from.
    """

    def __init__(
        self,
        *,
        chat: Chat | None,
        boost_id: str,
        remove_date: datetime | None = None,
        source: ChatBoostSource | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.chat = chat
        self.boost_id = boost_id
        self.remove_date = remove_date
        self.source = source

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ChatBoostRemoved:
        return cls(
            chat=_chat(client, data.get("chat")),
            boost_id=data["boost_id"],
            remove_date=timestamp_to_datetime(data.get("remove_date")),
            source=ChatBoostSource._parse(client, data.get("source")),
            client=client,
        )


class UserChatBoosts(Object):
    """The boosts a user gave a chat (:meth:`Client.get_user_chat_boosts`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        boosts (list[ChatBoost]): The user's boosts of the chat.
    """

    def __init__(self, *, boosts: list[ChatBoost] | None = None) -> None:
        self.boosts = boosts or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> UserChatBoosts:
        return cls(boosts=[ChatBoost._parse(client, item) for item in data.get("boosts") or []])
