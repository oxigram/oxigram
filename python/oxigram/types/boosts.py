"""Chat boosts (past Pyrogram 2.0.106): `ChatBoost` and its
`ChatBoostSource*` kinds, the `ChatBoostUpdated` and `ChatBoostRemoved`
updates and `UserChatBoosts` bots see, and the `ChatBoostStatus`,
`PrepaidGiveaway` and `MyBoost` of user accounts."""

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


class PrepaidGiveaway(Object):
    """A giveaway a chat paid for in advance and hasn't started yet: of
    Telegram Premium or of Telegram Stars.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The prepaid giveaway's id.
        winner_count (int): How many users will win.
        month_count (int): How many months of Telegram Premium each winner
            gets. ``None`` for a Telegram Star giveaway.
        star_count (int): The Telegram Stars split between the winners.
            ``None`` for a Telegram Premium giveaway.
        boost_count (int): How many times the giveaway boosts the chat, for
            Telegram Star giveaways. ``None`` otherwise.
        date (datetime): When it was paid for, in local time.
    """

    def __init__(
        self,
        *,
        id: str,
        winner_count: int,
        month_count: int | None = None,
        star_count: int | None = None,
        boost_count: int | None = None,
        date: datetime | None = None,
    ) -> None:
        self.id = id
        self.winner_count = winner_count
        self.month_count = month_count
        self.star_count = star_count
        self.boost_count = boost_count
        self.date = date

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> PrepaidGiveaway:
        return cls(
            id=data["id"],
            winner_count=data.get("winner_count") or 0,
            month_count=data.get("month_count"),
            star_count=data.get("star_count"),
            boost_count=data.get("boost_count"),
            date=timestamp_to_datetime(data.get("date")),
        )


class ChatBoostStatus(Object):
    """A chat's boost level and how far it is from the next one, as
    :meth:`Client.get_boosts_status` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        level (int): The chat's boost level.
        boost_count (int): How many times the chat is boosted.
        gift_code_boost_count (int): How many of those boosts come from
            Telegram Premium gift codes and giveaways.
        current_level_boost_count (int): The boosts the current level needed.
        next_level_boost_count (int): The boosts the next level needs.
            ``None`` at the highest level.
        premium_member_count (int): About how many of the chat's members
            have Telegram Premium. ``None`` when Telegram doesn't say.
        premium_member_percentage (float): The share of the members with
            Telegram Premium, in percent. ``None`` when Telegram doesn't say.
        boost_url (str): The link that boosts the chat.
        is_boosted (bool): Whether the account boosts the chat.
        applied_slot_ids (list[int]): The account's boost slots that boost
            the chat.
        prepaid_giveaways (list[PrepaidGiveaway]): The giveaways the chat
            paid for and hasn't started.
    """

    def __init__(
        self,
        *,
        level: int,
        boost_count: int,
        gift_code_boost_count: int = 0,
        current_level_boost_count: int = 0,
        next_level_boost_count: int | None = None,
        premium_member_count: int | None = None,
        premium_member_percentage: float | None = None,
        boost_url: str = "",
        is_boosted: bool = False,
        applied_slot_ids: list[int] | None = None,
        prepaid_giveaways: list[PrepaidGiveaway] | None = None,
    ) -> None:
        self.level = level
        self.boost_count = boost_count
        self.gift_code_boost_count = gift_code_boost_count
        self.current_level_boost_count = current_level_boost_count
        self.next_level_boost_count = next_level_boost_count
        self.premium_member_count = premium_member_count
        self.premium_member_percentage = premium_member_percentage
        self.boost_url = boost_url
        self.is_boosted = is_boosted
        self.applied_slot_ids = applied_slot_ids or []
        self.prepaid_giveaways = prepaid_giveaways or []

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> ChatBoostStatus:
        return cls(
            level=data.get("level") or 0,
            boost_count=data.get("boost_count") or 0,
            gift_code_boost_count=data.get("gift_code_boost_count") or 0,
            current_level_boost_count=data.get("current_level_boost_count") or 0,
            next_level_boost_count=data.get("next_level_boost_count"),
            premium_member_count=data.get("premium_member_count"),
            premium_member_percentage=data.get("premium_member_percentage"),
            boost_url=data.get("boost_url") or "",
            is_boosted=bool(data.get("is_boosted")),
            applied_slot_ids=list(data.get("applied_slot_ids") or []),
            prepaid_giveaways=[
                PrepaidGiveaway._parse(item) for item in data.get("prepaid_giveaways") or []
            ],
        )


class MyBoost(Object):
    """One of the account's boost slots: Telegram Premium users boost a chat
    from each slot they have.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        slot (int): The slot's id, for :meth:`Client.apply_boost`.
        chat (Chat): The chat the slot boosts. ``None`` for a free slot.
        date (datetime): When the slot boosted the chat, in local time.
        expiration_date (datetime): When the boost expires, in local time.
        cooldown_until_date (datetime): Until when the slot can't boost
            another chat, in local time. ``None`` when it can now.
    """

    def __init__(
        self,
        *,
        slot: int,
        chat: Chat | None = None,
        date: datetime | None = None,
        expiration_date: datetime | None = None,
        cooldown_until_date: datetime | None = None,
    ) -> None:
        self.slot = slot
        self.chat = chat
        self.date = date
        self.expiration_date = expiration_date
        self.cooldown_until_date = cooldown_until_date

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> MyBoost:
        return cls(
            slot=data["slot"],
            chat=_chat(client, data.get("chat")),
            date=timestamp_to_datetime(data.get("date")),
            expiration_date=timestamp_to_datetime(data.get("expiration_date")),
            cooldown_until_date=timestamp_to_datetime(data.get("cooldown_until_date")),
        )
