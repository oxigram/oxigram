"""Payments and paid media, past Pyrogram 2.0.106: `Invoice`,
`PaidMediaInfo` and its `PaidMedia` kinds, and the `SuccessfulPayment` and
`RefundedPayment` service messages."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .live_photo import LivePhoto
from .media import Video
from .object import Object
from .photo import Photo

if TYPE_CHECKING:
    from ..client import Client


class Invoice(Object):
    """An invoice for a payment (``Message.invoice``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        title (str): The product's name.
        description (str): The product's description.
        start_parameter (str): The deep-linking parameter that generates
            this invoice.
        currency (str): The three-letter ISO 4217 currency code, or ``XTR``
            for Telegram Stars.
        total_amount (int): The total price in the currency's smallest units
            (cents for USD, for example).
    """

    def __init__(
        self,
        *,
        title: str,
        description: str,
        start_parameter: str,
        currency: str,
        total_amount: int,
    ) -> None:
        self.title = title
        self.description = description
        self.start_parameter = start_parameter
        self.currency = currency
        self.total_amount = total_amount

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Invoice | None:
        if not data:
            return None
        return cls(
            title=data.get("title") or "",
            description=data.get("description") or "",
            start_parameter=data.get("start_parameter") or "",
            currency=data.get("currency") or "",
            total_amount=data.get("total_amount") or 0,
        )


class PaidMedia(Object):
    """One piece of paid media: :class:`PaidMediaPreview` until it's bought,
    then :class:`PaidMediaPhoto`, :class:`PaidMediaLivePhoto` or
    :class:`PaidMediaVideo`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"preview"``, ``"photo"``, ``"live_photo"`` or ``"video"``.
    """

    type: str

    @staticmethod
    def _from_dict(data: dict[str, Any]) -> PaidMedia | None:
        kind = data.get("type")
        if kind == "preview":
            return PaidMediaPreview(
                width=data.get("width"),
                height=data.get("height"),
                duration=data.get("duration"),
            )
        if kind == "photo":
            photo = Photo._from_dict(data.get("photo"))
            return PaidMediaPhoto(photo=photo) if photo is not None else None
        if kind == "live_photo":
            live_photo = LivePhoto._from_dict(data.get("live_photo"))
            return PaidMediaLivePhoto(live_photo=live_photo) if live_photo is not None else None
        if kind == "video" and data.get("video"):
            return PaidMediaVideo(video=Video(**data["video"]))
        return None


class PaidMediaPreview(PaidMedia):
    """Paid media that isn't bought yet: only its shape is known.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"preview"``.
        width (int): The media's width. ``None`` if unknown.
        height (int): The media's height. ``None`` if unknown.
        duration (int): For a video, its length in seconds. ``None``
            otherwise.
    """

    def __init__(
        self,
        *,
        width: int | None = None,
        height: int | None = None,
        duration: int | None = None,
    ) -> None:
        self.type = "preview"
        self.width = width
        self.height = height
        self.duration = duration


class PaidMediaPhoto(PaidMedia):
    """A bought paid photo.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"photo"``.
        photo (Photo): The photo.
    """

    def __init__(self, *, photo: Photo) -> None:
        self.type = "photo"
        self.photo = photo


class PaidMediaLivePhoto(PaidMedia):
    """A bought paid live photo.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"live_photo"``.
        live_photo (LivePhoto): The live photo.
    """

    def __init__(self, *, live_photo: LivePhoto) -> None:
        self.type = "live_photo"
        self.live_photo = live_photo


class PaidMediaVideo(PaidMedia):
    """A bought paid video.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"video"``.
        video (Video): The video.
    """

    def __init__(self, *, video: Video) -> None:
        self.type = "video"
        self.video = video


class PaidMediaInfo(Object):
    """Media that must be paid for in Telegram Stars to be seen
    (``Message.paid_media``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        star_count (int): How many Stars it costs.
        paid_media (list[PaidMedia]): The media: previews until bought.
    """

    def __init__(self, *, star_count: int, paid_media: list[PaidMedia]) -> None:
        self.star_count = star_count
        self.paid_media = paid_media

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> PaidMediaInfo | None:
        if not data:
            return None
        return cls(
            star_count=data.get("star_count") or 0,
            paid_media=[
                media
                for raw in data.get("paid_media") or []
                if (media := PaidMedia._from_dict(raw)) is not None
            ],
        )


class ShippingAddress(Object):
    """A shipping address (``OrderInfo.shipping_address``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        country_code (str): The two-letter ISO 3166-1 alpha-2 country code.
        state (str): The state, if any.
        city (str): The city.
        street_line1 (str): The first line of the address.
        street_line2 (str): The second line of the address.
        post_code (str): The postal code.
    """

    def __init__(
        self,
        *,
        country_code: str,
        state: str,
        city: str,
        street_line1: str,
        street_line2: str,
        post_code: str,
    ) -> None:
        self.country_code = country_code
        self.state = state
        self.city = city
        self.street_line1 = street_line1
        self.street_line2 = street_line2
        self.post_code = post_code

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ShippingAddress | None:
        if not data:
            return None
        return cls(
            country_code=data.get("country_code") or "",
            state=data.get("state") or "",
            city=data.get("city") or "",
            street_line1=data.get("street_line1") or "",
            street_line2=data.get("street_line2") or "",
            post_code=data.get("post_code") or "",
        )


class OrderInfo(Object):
    """What the user filled in when paying (``SuccessfulPayment.order_info``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The user's name. ``None`` if not asked for.
        phone_number (str): The user's phone number. ``None`` if not asked
            for.
        email (str): The user's email. ``None`` if not asked for.
        shipping_address (ShippingAddress): Where to ship the order. ``None``
            if not asked for.
    """

    def __init__(
        self,
        *,
        name: str | None = None,
        phone_number: str | None = None,
        email: str | None = None,
        shipping_address: ShippingAddress | None = None,
    ) -> None:
        self.name = name
        self.phone_number = phone_number
        self.email = email
        self.shipping_address = shipping_address

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> OrderInfo | None:
        if not data:
            return None
        return cls(
            name=data.get("name"),
            phone_number=data.get("phone_number"),
            email=data.get("email"),
            shipping_address=ShippingAddress._from_dict(data.get("shipping_address")),
        )


class SuccessfulPayment(Object):
    """The service message of a successful payment
    (``Message.successful_payment``).

    The bot that was paid sees every detail; the user who paid sees only
    what was paid, and the bot-side attributes are ``None`` there.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        currency (str): The three-letter ISO 4217 currency code, or ``XTR``
            for Telegram Stars.
        total_amount (int): The total price in the currency's smallest units
            (cents for USD, for example).
        invoice_payload (str): The bot's payload for the invoice. ``None`` on
            the payer's side.
        subscription_expiration_date (datetime): For a subscription, when it
            expires, in local time. ``None`` otherwise.
        is_recurring (bool): Whether the payment is a recurring payment for a
            subscription.
        is_first_recurring (bool): Whether the payment is a subscription's
            first.
        shipping_option_id (str): The shipping option the user picked.
            ``None`` without one, or on the payer's side.
        order_info (OrderInfo): What the user filled in. ``None`` if nothing
            was asked for, or on the payer's side.
        telegram_payment_charge_id (str): Telegram's id for the payment.
            ``None`` on the payer's side.
        provider_payment_charge_id (str): The payment provider's id for the
            payment. ``None`` on the payer's side.
    """

    def __init__(
        self,
        *,
        currency: str,
        total_amount: int,
        invoice_payload: str | None = None,
        subscription_expiration_date: datetime | None = None,
        is_recurring: bool | None = None,
        is_first_recurring: bool | None = None,
        shipping_option_id: str | None = None,
        order_info: OrderInfo | None = None,
        telegram_payment_charge_id: str | None = None,
        provider_payment_charge_id: str | None = None,
    ) -> None:
        self.currency = currency
        self.total_amount = total_amount
        self.invoice_payload = invoice_payload
        self.subscription_expiration_date = subscription_expiration_date
        self.is_recurring = is_recurring
        self.is_first_recurring = is_first_recurring
        self.shipping_option_id = shipping_option_id
        self.order_info = order_info
        self.telegram_payment_charge_id = telegram_payment_charge_id
        self.provider_payment_charge_id = provider_payment_charge_id

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> SuccessfulPayment:
        return cls(
            currency=data.get("currency") or "",
            total_amount=data.get("total_amount") or 0,
            invoice_payload=data.get("invoice_payload"),
            subscription_expiration_date=timestamp_to_datetime(
                data.get("subscription_expiration_date")
            ),
            is_recurring=data.get("is_recurring"),
            is_first_recurring=data.get("is_first_recurring"),
            shipping_option_id=data.get("shipping_option_id"),
            order_info=OrderInfo._from_dict(data.get("order_info")),
            telegram_payment_charge_id=data.get("telegram_payment_charge_id"),
            provider_payment_charge_id=data.get("provider_payment_charge_id"),
        )


class RefundedPayment(Object):
    """The service message of a refunded payment
    (``Message.refunded_payment``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        currency (str): The three-letter ISO 4217 currency code; ``XTR`` for
            Telegram Stars.
        total_amount (int): The refunded amount in the currency's smallest
            units.
        invoice_payload (str): The bot's payload for the invoice. ``None``
            without one.
        telegram_payment_charge_id (str): Telegram's id for the payment.
        provider_payment_charge_id (str): The payment provider's id for the
            payment. ``None`` without one.
    """

    def __init__(
        self,
        *,
        currency: str,
        total_amount: int,
        invoice_payload: str | None = None,
        telegram_payment_charge_id: str,
        provider_payment_charge_id: str | None = None,
    ) -> None:
        self.currency = currency
        self.total_amount = total_amount
        self.invoice_payload = invoice_payload
        self.telegram_payment_charge_id = telegram_payment_charge_id
        self.provider_payment_charge_id = provider_payment_charge_id

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> RefundedPayment:
        return cls(
            currency=data.get("currency") or "",
            total_amount=data.get("total_amount") or 0,
            invoice_payload=data.get("invoice_payload"),
            telegram_payment_charge_id=data.get("telegram_payment_charge_id") or "",
            provider_payment_charge_id=data.get("provider_payment_charge_id") or None,
        )
