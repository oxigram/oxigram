"""Suggested posts and channel direct messages, past Pyrogram 2.0.106:
`SuggestedPostInfo`, `SuggestedPostPrice`, `SuggestedPostParameters`,
`StarAmount`, `DirectMessagesTopic`, and the `SuggestedPostApproved`,
`SuggestedPostApprovalFailed`, `SuggestedPostDeclined`, `SuggestedPostPaid`
and `SuggestedPostRefunded` service messages."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from .message import Message


class StarAmount(Object):
    """An amount of Telegram Stars, fractions included.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        amount (int): The whole Stars, rounded towards 0; can be negative.
        nanostar_amount (int): The fraction, in billionths of a Star. ``None``
            for a whole amount.
    """

    def __init__(self, *, amount: int, nanostar_amount: int | None = None) -> None:
        self.amount = amount
        self.nanostar_amount = nanostar_amount

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> StarAmount | None:
        if not data:
            return None
        return cls(
            amount=data.get("amount") or 0,
            nanostar_amount=data.get("nanostar_amount") or None,
        )


class SuggestedPostPrice(Object):
    """The price of a suggested post.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        currency (str): ``"XTR"`` for Telegram Stars or ``"TON"`` for TON.
        amount (int): The price, in the currency's smallest units: Stars, or
            nanograms of TON.
    """

    def __init__(self, *, currency: str, amount: int) -> None:
        self.currency = currency
        self.amount = amount

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> SuggestedPostPrice | None:
        if not data:
            return None
        return cls(currency=data.get("currency") or "", amount=data.get("amount") or 0)


class SuggestedPostInfo(Object):
    """A suggested post: a message suggested for publication in a channel,
    sent to its direct messages chat (``Message.suggested_post_info``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        state (str): ``"pending"``, ``"approved"`` or ``"declined"``.
        price (SuggestedPostPrice): The price offered for the post. ``None``
            for an unpaid one.
        send_date (datetime): When the post is to be published, in local
            time. ``None`` if any time within 30 days will do.
    """

    def __init__(
        self,
        *,
        state: str,
        price: SuggestedPostPrice | None = None,
        send_date: datetime | None = None,
    ) -> None:
        self.state = state
        self.price = price
        self.send_date = send_date

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> SuggestedPostInfo | None:
        if not data:
            return None
        return cls(
            state=data.get("state") or "pending",
            price=SuggestedPostPrice._from_dict(data.get("price")),
            send_date=timestamp_to_datetime(data.get("send_date")),
        )


class SuggestedPostParameters(Object):
    """The terms of a post suggested to a channel: pass one as the
    ``suggested_post_parameters`` of a send to a channel's direct messages
    chat.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        price (SuggestedPostPrice): The price offered for publishing the post.
            ``None`` offers it for free.
        send_date (datetime): When the post is to be published: from 5 minutes
            to 30 days from now. ``None`` lets the channel's admins pick the
            time.

    Example:
        ```python
        from oxigram.types import SuggestedPostParameters, SuggestedPostPrice

        await app.send_message(
            direct_messages_chat_id,
            "Please publish this",
            suggested_post_parameters=SuggestedPostParameters(
                price=SuggestedPostPrice(currency="XTR", amount=100)
            ),
        )
        ```
    """

    def __init__(
        self,
        price: SuggestedPostPrice | None = None,
        send_date: datetime | None = None,
    ) -> None:
        self.price = price
        self.send_date = send_date


class DirectMessagesTopic(Object):
    """A topic of a channel's direct messages chat: the conversation with
    one user (``Message.direct_messages_topic``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        topic_id (int): The topic's id, the user's id.
        user (User): The user the topic is with.
    """

    def __init__(self, *, topic_id: int, user: User | None = None) -> None:
        self.topic_id = topic_id
        self.user = user

    @classmethod
    def _from_dict(
        cls, client: Client | None, data: dict[str, Any] | None
    ) -> DirectMessagesTopic | None:
        if not data:
            return None
        return cls(topic_id=data.get("topic_id") or 0, user=User._parse(client, data.get("user")))


class _SuggestedPostService(Object):
    """What every suggested-post service message carries."""

    suggested_post_message: Message | None


class SuggestedPostApproved(_SuggestedPostService):
    """The service message of a suggested post approved
    (``Message.suggested_post_approved``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        suggested_post_message (Message): The suggested post's message, when
            the service message is received and it still exists. ``None``
            otherwise.
        price (SuggestedPostPrice): The price paid for the post. ``None`` for
            an unpaid one.
        send_date (datetime): When the post will be published, in local time.
    """

    def __init__(
        self,
        *,
        suggested_post_message: Message | None = None,
        price: SuggestedPostPrice | None = None,
        send_date: datetime | None = None,
    ) -> None:
        self.suggested_post_message = suggested_post_message
        self.price = price
        self.send_date = send_date

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuggestedPostApproved:
        return cls(
            price=SuggestedPostPrice._from_dict(data.get("price")),
            send_date=timestamp_to_datetime(data.get("send_date")),
        )


class SuggestedPostApprovalFailed(_SuggestedPostService):
    """The service message of a suggested post whose approval failed, the
    user who suggested it lacking the funds (``Message.suggested_post_approval_failed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        suggested_post_message (Message): The suggested post's message, when
            the service message is received and it still exists. ``None``
            otherwise.
        price (SuggestedPostPrice): The price the post was to be paid.
    """

    def __init__(
        self,
        *,
        suggested_post_message: Message | None = None,
        price: SuggestedPostPrice | None = None,
    ) -> None:
        self.suggested_post_message = suggested_post_message
        self.price = price

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuggestedPostApprovalFailed:
        return cls(price=SuggestedPostPrice._from_dict(data.get("price")))


class SuggestedPostDeclined(_SuggestedPostService):
    """The service message of a suggested post declined
    (``Message.suggested_post_declined``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        suggested_post_message (Message): The suggested post's message, when
            the service message is received and it still exists. ``None``
            otherwise.
        comment (str): Why the post was declined. ``None`` without a comment.
    """

    def __init__(
        self, *, suggested_post_message: Message | None = None, comment: str | None = None
    ) -> None:
        self.suggested_post_message = suggested_post_message
        self.comment = comment

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuggestedPostDeclined:
        return cls(comment=data.get("comment"))


class SuggestedPostPaid(_SuggestedPostService):
    """The service message of a payment received for a suggested post
    (``Message.suggested_post_paid``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        suggested_post_message (Message): The suggested post's message, when
            the service message is received and it still exists. ``None``
            otherwise.
        currency (str): ``"XTR"`` for Telegram Stars or ``"TON"`` for TON.
        amount (int): For a payment in TON, the nanograms the channel
            received. ``None`` otherwise.
        star_amount (StarAmount): For a payment in Stars, the Stars the
            channel received. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        suggested_post_message: Message | None = None,
        currency: str,
        amount: int | None = None,
        star_amount: StarAmount | None = None,
    ) -> None:
        self.suggested_post_message = suggested_post_message
        self.currency = currency
        self.amount = amount
        self.star_amount = star_amount

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuggestedPostPaid:
        return cls(
            currency=data.get("currency") or "",
            amount=data.get("amount"),
            star_amount=StarAmount._from_dict(data.get("star_amount")),
        )


class SuggestedPostRefunded(_SuggestedPostService):
    """The service message of a payment for a suggested post refunded
    (``Message.suggested_post_refunded``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        suggested_post_message (Message): The suggested post's message, when
            the service message is received and it still exists. ``None``
            otherwise.
        reason (str): ``"post_deleted"`` if the post was deleted within 24
            hours of being published, or unscheduled before it was, or
            ``"payment_refunded"`` if the payer had the payment refunded.
    """

    def __init__(self, *, suggested_post_message: Message | None = None, reason: str) -> None:
        self.suggested_post_message = suggested_post_message
        self.reason = reason

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuggestedPostRefunded:
        return cls(reason=data.get("reason") or "")
