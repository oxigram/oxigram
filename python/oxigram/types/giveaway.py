"""Giveaways and boosts, past Pyrogram 2.0.106: `Giveaway`,
`GiveawayWinners`, and the `GiveawayCreated`, `GiveawayCompleted` and
`ChatBoostAdded` service messages."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .chat import Chat
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from .message import Message


def _chat(client: Client | None, data: dict[str, Any] | None) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


class Giveaway(Object):
    """A scheduled giveaway (``Message.giveaway``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chats (list[Chat]): The chats a user must join to take part.
        winners_selection_date (datetime): When the winners are picked, in
            local time.
        winner_count (int): How many users win.
        only_new_members (bool): Whether only users who join the chats after
            the giveaway starts can win.
        has_public_winners (bool): Whether the winners will be listed for
            everyone to see.
        prize_description (str): What else the winners get, if anything.
            ``None`` otherwise.
        country_codes (list[str]): The countries (ISO 3166-1 alpha-2 codes)
            whose users may take part. ``None`` for every country.
        prize_star_count (int): For a Telegram Star giveaway, how many Stars
            are split among the winners. ``None`` otherwise.
        premium_subscription_month_count (int): For a Telegram Premium
            giveaway, how many months of Premium each winner gets. ``None``
            otherwise.
    """

    def __init__(
        self,
        *,
        chats: list[Chat],
        winners_selection_date: datetime | None = None,
        winner_count: int,
        only_new_members: bool | None = None,
        has_public_winners: bool | None = None,
        prize_description: str | None = None,
        country_codes: list[str] | None = None,
        prize_star_count: int | None = None,
        premium_subscription_month_count: int | None = None,
    ) -> None:
        self.chats = chats
        self.winners_selection_date = winners_selection_date
        self.winner_count = winner_count
        self.only_new_members = only_new_members
        self.has_public_winners = has_public_winners
        self.prize_description = prize_description
        self.country_codes = country_codes
        self.prize_star_count = prize_star_count
        self.premium_subscription_month_count = premium_subscription_month_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> Giveaway | None:
        if not data:
            return None
        return cls(
            chats=[chat for raw in data.get("chats") or [] if (chat := _chat(client, raw))],
            winners_selection_date=timestamp_to_datetime(data.get("winners_selection_date")),
            winner_count=data.get("winner_count") or 0,
            only_new_members=data.get("only_new_members"),
            has_public_winners=data.get("has_public_winners"),
            prize_description=data.get("prize_description"),
            country_codes=data.get("country_codes"),
            prize_star_count=data.get("prize_star_count"),
            premium_subscription_month_count=data.get("premium_subscription_month_count"),
        )


class GiveawayWinners(Object):
    """The results of a giveaway with public winners (``Message.giveaway_winners``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The chat that ran the giveaway.
        giveaway_message_id (int): The id of the giveaway's message in
            ``chat``.
        winners_selection_date (datetime): When the winners were picked, in
            local time.
        winner_count (int): How many users won.
        winners (list[User]): The winners.
        additional_chat_count (int): How many other chats a user had to join
            to take part, besides ``chat``. ``None`` for none.
        prize_star_count (int): For a Telegram Star giveaway, how many Stars
            were split among the winners. ``None`` otherwise.
        premium_subscription_month_count (int): For a Telegram Premium
            giveaway, how many months of Premium each winner got. ``None``
            otherwise.
        unclaimed_prize_count (int): How many prizes no one won.
        only_new_members (bool): Whether only users who joined after the
            giveaway started could win.
        was_refunded (bool): Whether the giveaway was canceled and its
            payment refunded.
        prize_description (str): What else the winners get, if anything.
            ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        chat: Chat | None = None,
        giveaway_message_id: int,
        winners_selection_date: datetime | None = None,
        winner_count: int,
        winners: list[User],
        additional_chat_count: int | None = None,
        prize_star_count: int | None = None,
        premium_subscription_month_count: int | None = None,
        unclaimed_prize_count: int | None = None,
        only_new_members: bool | None = None,
        was_refunded: bool | None = None,
        prize_description: str | None = None,
    ) -> None:
        self.chat = chat
        self.giveaway_message_id = giveaway_message_id
        self.winners_selection_date = winners_selection_date
        self.winner_count = winner_count
        self.winners = winners
        self.additional_chat_count = additional_chat_count
        self.prize_star_count = prize_star_count
        self.premium_subscription_month_count = premium_subscription_month_count
        self.unclaimed_prize_count = unclaimed_prize_count
        self.only_new_members = only_new_members
        self.was_refunded = was_refunded
        self.prize_description = prize_description

    @classmethod
    def _from_dict(
        cls, client: Client | None, data: dict[str, Any] | None
    ) -> GiveawayWinners | None:
        if not data:
            return None
        return cls(
            chat=_chat(client, data.get("chat")),
            giveaway_message_id=data.get("giveaway_message_id") or 0,
            winners_selection_date=timestamp_to_datetime(data.get("winners_selection_date")),
            winner_count=data.get("winner_count") or 0,
            winners=[
                user for raw in data.get("winners") or [] if (user := User._parse(client, raw))
            ],
            additional_chat_count=data.get("additional_chat_count"),
            prize_star_count=data.get("prize_star_count"),
            premium_subscription_month_count=data.get("premium_subscription_month_count"),
            unclaimed_prize_count=data.get("unclaimed_prize_count"),
            only_new_members=data.get("only_new_members"),
            was_refunded=data.get("was_refunded"),
            prize_description=data.get("prize_description"),
        )


class GiveawayCreated(Object):
    """The service message of a giveaway that was scheduled
    (``Message.giveaway_created``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        prize_star_count (int): For a Telegram Star giveaway, how many Stars
            will be split among the winners. ``None`` otherwise.
    """

    def __init__(self, *, prize_star_count: int | None = None) -> None:
        self.prize_star_count = prize_star_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> GiveawayCreated:
        return cls(prize_star_count=data.get("prize_star_count"))


class GiveawayCompleted(Object):
    """The service message of a giveaway without public winners that ended
    (``Message.giveaway_completed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        winner_count (int): How many users won.
        unclaimed_prize_count (int): How many prizes no one won.
        giveaway_message (Message): The giveaway's message, when the service
            message is received and it still exists. ``None`` otherwise.
        is_star_giveaway (bool): Whether the prize was Telegram Stars.
    """

    def __init__(
        self,
        *,
        winner_count: int,
        unclaimed_prize_count: int | None = None,
        giveaway_message: Message | None = None,
        is_star_giveaway: bool | None = None,
    ) -> None:
        self.winner_count = winner_count
        self.unclaimed_prize_count = unclaimed_prize_count
        self.giveaway_message = giveaway_message
        self.is_star_giveaway = is_star_giveaway

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> GiveawayCompleted:
        return cls(
            winner_count=data.get("winner_count") or 0,
            unclaimed_prize_count=data.get("unclaimed_prize_count"),
            is_star_giveaway=data.get("is_star_giveaway"),
        )


class ChatBoostAdded(Object):
    """The service message of a user boosting the chat (``Message.boost_added``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        boost_count (int): How many boosts the user added.
    """

    def __init__(self, *, boost_count: int) -> None:
        self.boost_count = boost_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChatBoostAdded:
        return cls(boost_count=data.get("boost_count") or 0)


class GiveawayInfo(Object):
    """What a user account knows of a giveaway: whether it takes part in an
    ongoing one, or whether it won a finished one
    (:meth:`Client.get_giveaway_info`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        is_completed (bool): Whether the winners were chosen.
        creation_date (datetime): When the giveaway started.
        is_participating (bool): Whether you take part. Ongoing giveaways
            only.
        is_preparing_results (bool): Whether the winners are being chosen.
            Ongoing giveaways only.
        joined_too_early_date (datetime): When you joined one of the
            giveaway's channels, if that was too early to take part.
            ``None`` otherwise.
        admin_disallowed_chat_id (int): The id of a channel among the
            giveaway's that you administer, which keeps you out. ``None``
            otherwise.
        disallowed_country (str): Your country's two-letter code, when users
            from it can't take part. ``None`` otherwise.
        actual_winners_selection_date (datetime): When the winners were
            chosen. Finished giveaways only.
        is_winner (bool): Whether you won. Finished giveaways only.
        was_refunded (bool): Whether the giveaway was canceled and its
            boosts refunded. Finished giveaways only.
        gift_code (str): The Telegram Premium gift code you won. ``None``
            otherwise.
        prize_star_count (int): How many Telegram Stars you won. ``None``
            otherwise.
        winner_count (int): How many users won. Finished giveaways only.
        activation_count (int): How many of the won gift codes were used.
            Finished giveaways only.
    """

    def __init__(
        self,
        *,
        is_completed: bool = False,
        creation_date: datetime | None = None,
        is_participating: bool = False,
        is_preparing_results: bool = False,
        joined_too_early_date: datetime | None = None,
        admin_disallowed_chat_id: int | None = None,
        disallowed_country: str | None = None,
        actual_winners_selection_date: datetime | None = None,
        is_winner: bool = False,
        was_refunded: bool = False,
        gift_code: str | None = None,
        prize_star_count: int | None = None,
        winner_count: int | None = None,
        activation_count: int | None = None,
    ) -> None:
        self.is_completed = is_completed
        self.creation_date = creation_date
        self.is_participating = is_participating
        self.is_preparing_results = is_preparing_results
        self.joined_too_early_date = joined_too_early_date
        self.admin_disallowed_chat_id = admin_disallowed_chat_id
        self.disallowed_country = disallowed_country
        self.actual_winners_selection_date = actual_winners_selection_date
        self.is_winner = is_winner
        self.was_refunded = was_refunded
        self.gift_code = gift_code
        self.prize_star_count = prize_star_count
        self.winner_count = winner_count
        self.activation_count = activation_count

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> GiveawayInfo:
        return cls(
            is_completed=bool(data.get("is_completed")),
            creation_date=timestamp_to_datetime(data.get("creation_date")),
            is_participating=bool(data.get("is_participating")),
            is_preparing_results=bool(data.get("is_preparing_results")),
            joined_too_early_date=timestamp_to_datetime(data.get("joined_too_early_date")),
            admin_disallowed_chat_id=data.get("admin_disallowed_chat_id"),
            disallowed_country=data.get("disallowed_country"),
            actual_winners_selection_date=timestamp_to_datetime(
                data.get("actual_winners_selection_date")
            ),
            is_winner=bool(data.get("is_winner")),
            was_refunded=bool(data.get("was_refunded")),
            gift_code=data.get("gift_code"),
            prize_star_count=data.get("prize_star_count"),
            winner_count=data.get("winner_count"),
            activation_count=data.get("activation_count"),
        )
