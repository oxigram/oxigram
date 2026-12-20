"""Payments and paid media, past Pyrogram 2.0.106: invoice and paid-media
messages, the payment service messages, and what the shims see of them."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageMediaType, MessageServiceType
from oxigram.types import (
    ExternalReplyInfo,
    Message,
    PaidMediaPhoto,
    PaidMediaPreview,
    PaidMediaVideo,
)

PHOTO = {
    "v": 1,
    "file_id": "AgAD",
    "file_unique_id": "AQAD",
    "width": 800,
    "height": 600,
    "file_size": 1000,
    "date": 60,
}
VIDEO = {
    "file_id": "BAAD",
    "file_unique_id": "AgAD",
    "width": 1280,
    "height": 720,
    "duration": 61,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_payments", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_invoice_media():
    app, msg = message(
        media="invoice",
        invoice={
            "title": "Cake",
            "description": "A cake",
            "start_parameter": "cake",
            "currency": "USD",
            "total_amount": 1050,
        },
    )
    assert msg.media is MessageMediaType.INVOICE
    assert msg.invoice is not None
    assert (msg.invoice.title, msg.invoice.currency, msg.invoice.total_amount) == (
        "Cake",
        "USD",
        1050,
    )
    assert asyncio.run(filters.invoice(app, msg))
    assert asyncio.run(filters.media(app, msg))


def test_paid_media():
    app, msg = message(
        media="paid_media",
        caption="Buy me",
        paid_media={
            "star_count": 25,
            "paid_media": [
                {"type": "preview", "width": 640, "height": 480, "duration": 12},
                {"type": "photo", "photo": PHOTO},
                {"type": "video", "video": VIDEO},
                {"type": "live_photo"},
            ],
        },
    )
    assert msg.media is MessageMediaType.PAID_MEDIA
    assert msg.caption == "Buy me"
    info = msg.paid_media
    assert info.star_count == 25
    preview, photo, video = info.paid_media
    assert isinstance(preview, PaidMediaPreview)
    assert (preview.type, preview.width, preview.duration) == ("preview", 640, 12)
    assert isinstance(photo, PaidMediaPhoto)
    assert photo.photo.file_id == "AgAD"
    assert isinstance(video, PaidMediaVideo)
    assert video.video.width == 1280
    assert asyncio.run(filters.paid_media(app, msg))


def test_external_reply_media():
    reply = ExternalReplyInfo._from_dict(
        None,
        {
            "media": "paid_media",
            "paid_media": {"star_count": 5, "paid_media": []},
        },
    )
    assert reply.media is MessageMediaType.PAID_MEDIA
    assert reply.paid_media.star_count == 5
    assert reply.invoice is None


def test_successful_payment():
    app, msg = message(
        service="successful_payment",
        successful_payment={
            "currency": "XTR",
            "total_amount": 5,
            "invoice_payload": "order-1",
            "subscription_expiration_date": 1750000000,
            "is_recurring": True,
            "is_first_recurring": True,
            "shipping_option_id": "fast",
            "order_info": {
                "name": "Ann",
                "shipping_address": {
                    "country_code": "BR",
                    "state": "",
                    "city": "Town",
                    "street_line1": "1 Main St",
                    "street_line2": "",
                    "post_code": "123",
                },
            },
            "telegram_payment_charge_id": "tg",
            "provider_payment_charge_id": "prov",
        },
    )
    assert msg.service is MessageServiceType.SUCCESSFUL_PAYMENT
    payment = msg.successful_payment
    assert (payment.currency, payment.total_amount, payment.invoice_payload) == (
        "XTR",
        5,
        "order-1",
    )
    assert payment.subscription_expiration_date is not None
    assert payment.order_info.name == "Ann"
    assert payment.order_info.shipping_address.city == "Town"
    assert payment.telegram_payment_charge_id == "tg"
    assert asyncio.run(filters.successful_payment(app, msg))

    # the payer's side carries less
    _, msg = message(
        service="successful_payment",
        successful_payment={"currency": "USD", "total_amount": 300, "is_recurring": False},
    )
    assert msg.successful_payment.invoice_payload is None
    assert msg.successful_payment.order_info is None


def test_refunded_payment():
    app, msg = message(
        service="refunded_payment",
        refunded_payment={
            "currency": "XTR",
            "total_amount": 5,
            "invoice_payload": "order-1",
            "telegram_payment_charge_id": "tg",
            "provider_payment_charge_id": "",
        },
    )
    assert msg.service is MessageServiceType.REFUNDED_PAYMENT
    refund = msg.refunded_payment
    assert (refund.total_amount, refund.telegram_payment_charge_id) == (5, "tg")
    assert refund.provider_payment_charge_id is None
    assert asyncio.run(filters.refunded_payment(app, msg))


def test_the_shims_see_no_new_kinds():
    _, msg = message(
        pyrogram.Client,
        service="successful_payment",
        successful_payment={"currency": "USD", "total_amount": 300},
    )
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        media="paid_media",
        caption="Buy me",
        paid_media={"star_count": 25, "paid_media": []},
    )
    # no media there, and the caption is text, as Pyrogram had it
    assert msg.media is None
    assert (msg.text, msg.caption) == ("Buy me", None)
