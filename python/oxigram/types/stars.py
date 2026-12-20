"""Telegram Stars transactions, past Pyrogram 2.0.106: `StarTransactions`,
`StarTransaction`, the `TransactionPartner*` kinds, `AffiliateInfo` and the
`RevenueWithdrawalState*` kinds."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .chat import Chat
from .gifts import Gift
from .object import Object
from .payments import PaidMedia
from .user import User

if TYPE_CHECKING:
    from ..client import Client


def _chat(client: Client | None, data: dict[str, Any] | None) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


def _date(value: int | None) -> datetime | None:
    return timestamp_to_datetime(value) if value else None


class RevenueWithdrawalState(Object):
    """How a withdrawal of Telegram Stars is going:
    :class:`RevenueWithdrawalStatePending`,
    :class:`RevenueWithdrawalStateSucceeded` or
    :class:`RevenueWithdrawalStateFailed`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"pending"``, ``"succeeded"`` or ``"failed"``.
    """

    type: str

    @staticmethod
    def _from_dict(data: dict[str, Any] | None) -> RevenueWithdrawalState | None:
        kind = (data or {}).get("type")
        if kind == "pending":
            return RevenueWithdrawalStatePending()
        if kind == "succeeded":
            assert data is not None
            return RevenueWithdrawalStateSucceeded(
                date=_date(data.get("date")), url=data.get("url") or ""
            )
        if kind == "failed":
            return RevenueWithdrawalStateFailed()
        return None


class RevenueWithdrawalStatePending(RevenueWithdrawalState):
    """The withdrawal is in progress.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"pending"``.
    """

    type = "pending"


class RevenueWithdrawalStateSucceeded(RevenueWithdrawalState):
    """The withdrawal went through.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"succeeded"``.
        date (datetime): When it was completed.
        url (str): A page with the withdrawal's details.
    """

    type = "succeeded"

    def __init__(self, *, date: datetime | None, url: str) -> None:
        self.date = date
        self.url = url


class RevenueWithdrawalStateFailed(RevenueWithdrawalState):
    """The withdrawal failed, and the Telegram Stars were given back.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"failed"``.
    """

    type = "failed"


class AffiliateInfo(Object):
    """The affiliate who got a commission from a sale.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        affiliate_user (User): The bot or user who got the commission. ``None``
            when a chat got it.
        affiliate_chat (Chat): The chat that got the commission. ``None`` when
            a user or bot got it.
        commission_per_mille (int): The Telegram Stars the affiliate gets for
            every 1000 Stars the bot gets from the users they brought.
        amount (int): The whole Telegram Stars the affiliate got from this sale,
            rounded towards 0; negative for a refund.
        nanostar_amount (int): The fraction, in billionths of a Star. ``None``
            for a whole amount.
    """

    def __init__(
        self,
        *,
        affiliate_user: User | None = None,
        affiliate_chat: Chat | None = None,
        commission_per_mille: int,
        amount: int,
        nanostar_amount: int | None = None,
    ) -> None:
        self.affiliate_user = affiliate_user
        self.affiliate_chat = affiliate_chat
        self.commission_per_mille = commission_per_mille
        self.amount = amount
        self.nanostar_amount = nanostar_amount

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> AffiliateInfo | None:
        if not data:
            return None
        return cls(
            affiliate_user=User._parse(client, data.get("affiliate_user")),
            affiliate_chat=_chat(client, data.get("affiliate_chat")),
            commission_per_mille=data.get("commission_per_mille") or 0,
            amount=data.get("amount") or 0,
            nanostar_amount=data.get("nanostar_amount") or None,
        )


class TransactionPartner(Object):
    """Who a Telegram Stars transaction was with: one of
    :class:`TransactionPartnerUser`, :class:`TransactionPartnerChat`,
    :class:`TransactionPartnerAffiliateProgram`,
    :class:`TransactionPartnerFragment`,
    :class:`TransactionPartnerTelegramAds`,
    :class:`TransactionPartnerTelegramApi` and
    :class:`TransactionPartnerOther`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"user"``, ``"chat"``, ``"affiliate_program"``,
            ``"fragment"``, ``"telegram_ads"``, ``"telegram_api"`` or
            ``"other"``.
    """

    type: str

    @staticmethod
    def _from_dict(client: Client | None, data: dict[str, Any] | None) -> TransactionPartner | None:
        if not data:
            return None
        kind = data.get("type")
        if kind == "user":
            paid_media = data.get("paid_media")
            return TransactionPartnerUser(
                transaction_type=data.get("transaction_type") or "",
                user=User._parse(client, data.get("user")),
                affiliate=AffiliateInfo._from_dict(client, data.get("affiliate")),
                invoice_payload=data.get("invoice_payload"),
                subscription_period=data.get("subscription_period"),
                paid_media=None
                if paid_media is None
                else [m for m in map(PaidMedia._from_dict, paid_media) if m is not None],
                paid_media_payload=data.get("paid_media_payload"),
                gift=Gift._from_dict(client, data.get("gift")),
                premium_subscription_duration=data.get("premium_subscription_duration"),
            )
        if kind == "chat":
            return TransactionPartnerChat(
                chat=_chat(client, data.get("chat")),
                gift=Gift._from_dict(client, data.get("gift")),
            )
        if kind == "affiliate_program":
            return TransactionPartnerAffiliateProgram(
                sponsor_user=User._parse(client, data.get("sponsor_user")),
                commission_per_mille=data.get("commission_per_mille") or 0,
            )
        if kind == "fragment":
            return TransactionPartnerFragment(
                withdrawal_state=RevenueWithdrawalState._from_dict(data.get("withdrawal_state"))
            )
        if kind == "telegram_ads":
            return TransactionPartnerTelegramAds()
        if kind == "telegram_api":
            return TransactionPartnerTelegramApi(request_count=data.get("request_count") or 0)
        return TransactionPartnerOther()


class TransactionPartnerUser(TransactionPartner):
    """A transaction with a user.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"user"``.
        transaction_type (str): What the transaction was:
            ``"invoice_payment"`` (a payment of an invoice),
            ``"paid_media_payment"`` (a purchase of paid media),
            ``"gift_purchase"`` (a gift the bot sent), ``"premium_purchase"``
            (Telegram Premium the bot gifted) or ``"business_account_transfer"``
            (Stars sent from a business account the bot manages).
        user (User): The user.
        affiliate (AffiliateInfo): The affiliate who got a commission from the
            sale; ``"invoice_payment"`` and ``"paid_media_payment"`` only.
            ``None`` for none.
        invoice_payload (str): The bot's payload of the invoice;
            ``"invoice_payment"`` only.
        subscription_period (int): How long the subscription paid for lasts,
            in seconds; ``"invoice_payment"`` only.
        paid_media (list[PaidMedia]): The paid media bought;
            ``"paid_media_payment"`` only.
        paid_media_payload (str): The bot's payload of the paid media;
            ``"paid_media_payment"`` only.
        gift (Gift): The gift the bot sent; ``"gift_purchase"`` only.
        premium_subscription_duration (int): How many months of Telegram
            Premium the bot gifted; ``"premium_purchase"`` only.
    """

    type = "user"

    def __init__(
        self,
        *,
        transaction_type: str,
        user: User | None,
        affiliate: AffiliateInfo | None = None,
        invoice_payload: str | None = None,
        subscription_period: int | None = None,
        paid_media: list[PaidMedia] | None = None,
        paid_media_payload: str | None = None,
        gift: Gift | None = None,
        premium_subscription_duration: int | None = None,
    ) -> None:
        self.transaction_type = transaction_type
        self.user = user
        self.affiliate = affiliate
        self.invoice_payload = invoice_payload
        self.subscription_period = subscription_period
        self.paid_media = paid_media
        self.paid_media_payload = paid_media_payload
        self.gift = gift
        self.premium_subscription_duration = premium_subscription_duration


class TransactionPartnerChat(TransactionPartner):
    """A transaction with a chat: a gift the bot sent it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"chat"``.
        chat (Chat): The chat.
        gift (Gift): The gift the bot sent the chat.
    """

    type = "chat"

    def __init__(self, *, chat: Chat | None, gift: Gift | None = None) -> None:
        self.chat = chat
        self.gift = gift


class TransactionPartnerAffiliateProgram(TransactionPartner):
    """The affiliate program that paid the bot a commission.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"affiliate_program"``.
        sponsor_user (User): The bot that runs the affiliate program.
        commission_per_mille (int): The Telegram Stars the bot gets for every
            1000 Stars the sponsor gets from the users the bot brought.
    """

    type = "affiliate_program"

    def __init__(self, *, sponsor_user: User | None = None, commission_per_mille: int) -> None:
        self.sponsor_user = sponsor_user
        self.commission_per_mille = commission_per_mille


class TransactionPartnerFragment(TransactionPartner):
    """A withdrawal of Telegram Stars to Fragment.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"fragment"``.
        withdrawal_state (RevenueWithdrawalState): How the withdrawal is going.
            ``None`` when it isn't one.
    """

    type = "fragment"

    def __init__(self, *, withdrawal_state: RevenueWithdrawalState | None = None) -> None:
        self.withdrawal_state = withdrawal_state


class TransactionPartnerTelegramAds(TransactionPartner):
    """A withdrawal of Telegram Stars to the Telegram Ads platform.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"telegram_ads"``.
    """

    type = "telegram_ads"


class TransactionPartnerTelegramApi(TransactionPartner):
    """A payment for sends past the broadcast limit
    (``allow_paid_broadcast``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"telegram_api"``.
        request_count (int): How many requests past the limit were paid for.
    """

    type = "telegram_api"

    def __init__(self, *, request_count: int) -> None:
        self.request_count = request_count


class TransactionPartnerOther(TransactionPartner):
    """A transaction with someone the other kinds don't describe.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"other"``.
    """

    type = "other"


class StarTransaction(Object):
    """A Telegram Stars transaction of the bot's.

    Stars that came in have a ``source``, Stars that went out a
    ``receiver``. A refund has the id of the payment it refunds.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The transaction's id: for a payment from a user, its
            :attr:`~oxigram.types.SuccessfulPayment.telegram_payment_charge_id`.
        amount (int): The whole Telegram Stars moved.
        nanostar_amount (int): The fraction, in billionths of a Star. ``None``
            for a whole amount.
        date (datetime): When the transaction was made.
        source (TransactionPartner): Who the Stars came from, for Stars that
            came in.
        receiver (TransactionPartner): Who the Stars went to, for Stars that
            went out.
    """

    def __init__(
        self,
        *,
        id: str,
        amount: int,
        nanostar_amount: int | None = None,
        date: datetime | None,
        source: TransactionPartner | None = None,
        receiver: TransactionPartner | None = None,
    ) -> None:
        self.id = id
        self.amount = amount
        self.nanostar_amount = nanostar_amount
        self.date = date
        self.source = source
        self.receiver = receiver

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> StarTransaction:
        return cls(
            id=data.get("id") or "",
            amount=data.get("amount") or 0,
            nanostar_amount=data.get("nanostar_amount") or None,
            date=_date(data.get("date")),
            source=TransactionPartner._from_dict(client, data.get("source")),
            receiver=TransactionPartner._from_dict(client, data.get("receiver")),
        )


class StarTransactions(Object):
    """A list of Telegram Stars transactions, as
    :meth:`Client.get_star_transactions` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        transactions (list[StarTransaction]): The transactions, newest first.
    """

    def __init__(self, *, transactions: list[StarTransaction]) -> None:
        self.transactions = transactions


class StarSubscription(Object):
    """A Telegram Stars subscription of a user account: to a channel, paid
    through its invite link, or to a bot's service, paid through an invoice
    (:meth:`Client.get_star_subscriptions`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The subscription's id, as
            :meth:`Client.edit_star_subscription` takes it.
        chat (Chat): The channel or bot subscribed to.
        expiration_date (datetime): When the current period ends.
        period (int): How long each period lasts, in seconds.
        star_count (int): How many Telegram Stars each period costs.
        is_canceled (bool): Whether you canceled it; it then ends with the
            current period.
        is_canceled_by_bot (bool): Whether the bot canceled it.
        is_expiring (bool): Whether it ends soon and your balance can't
            renew it.
        can_reuse (bool): Whether you can rejoin the channel without paying
            again, until the period ends.
        invite_link (str): The channel invite link it was bought through.
            ``None`` for a bot's subscription.
        title (str): The bot's name for the subscription. ``None`` for a
            channel's.
        invoice_link (str): The bot's invoice link it was bought through.
            ``None`` for a channel's subscription.
    """

    def __init__(
        self,
        *,
        id: str,
        chat: Chat | None = None,
        expiration_date: datetime | None = None,
        period: int = 0,
        star_count: int = 0,
        is_canceled: bool = False,
        is_canceled_by_bot: bool = False,
        is_expiring: bool = False,
        can_reuse: bool = False,
        invite_link: str | None = None,
        title: str | None = None,
        invoice_link: str | None = None,
    ) -> None:
        self.id = id
        self.chat = chat
        self.expiration_date = expiration_date
        self.period = period
        self.star_count = star_count
        self.is_canceled = is_canceled
        self.is_canceled_by_bot = is_canceled_by_bot
        self.is_expiring = is_expiring
        self.can_reuse = can_reuse
        self.invite_link = invite_link
        self.title = title
        self.invoice_link = invoice_link

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StarSubscription:
        return cls(
            id=data.get("id") or "",
            chat=_chat(client, data.get("chat")),
            expiration_date=_date(data.get("expiration_date")),
            period=data.get("period") or 0,
            star_count=data.get("star_count") or 0,
            is_canceled=bool(data.get("is_canceled")),
            is_canceled_by_bot=bool(data.get("is_canceled_by_bot")),
            is_expiring=bool(data.get("is_expiring")),
            can_reuse=bool(data.get("can_reuse")),
            invite_link=data.get("invite_link"),
            title=data.get("title"),
            invoice_link=data.get("invoice_link"),
        )
