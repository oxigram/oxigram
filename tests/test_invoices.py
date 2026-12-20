"""Invoices past Pyrogram 2.0.106: ``Client.send_invoice``,
``Client.create_invoice_link``, ``Message.reply_invoice`` and the Pay
button."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder, envelope
from oxigram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
)
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]
STARS = [LabeledPrice("Premium plan", 50)]


def _client():
    app = oxigram.Client("t_invoices", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"create_invoice_link": "https://t.me/$abc"},
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


def test_a_stars_invoice_sends_only_what_it_has():
    app, native = _client()
    message = run(app.send_invoice(111, "Plan", "A month", "plan-1", "XTR", STARS))
    assert isinstance(message, Message)
    call = native.last("send_invoice")
    assert call.args == {
        "chat_id": 111,
        "invoice": {
            "title": "Plan",
            "description": "A month",
            "payload": "plan-1",
            "currency": "XTR",
            "prices": [{"label": "Premium plan", "amount": 50}],
        },
        "send_options": None,
        "reply_markup": None,
    }


def test_a_provider_invoice_carries_every_field():
    app, native = _client()
    run(
        app.send_invoice(
            111,
            "Shirt",
            "A shirt",
            b"order-7",
            "USD",
            [LabeledPrice("Shirt", 1500), LabeledPrice("Discount", -200)],
            provider_token="tok",
            max_tip_amount=500,
            suggested_tip_amounts=[100, 300],
            start_parameter="shirt",
            provider_data='{"a": 1}',
            photo_url="https://a.example/shirt.jpg",
            photo_size=1000,
            photo_width=64,
            photo_height=64,
            need_name=True,
            need_phone_number=True,
            need_email=True,
            need_shipping_address=True,
            send_phone_number_to_provider=True,
            send_email_to_provider=True,
            is_flexible=True,
            disable_notification=True,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Pay $15", pay=True)]]),
        )
    )
    call = native.last("send_invoice")
    assert call["invoice"] == {
        "title": "Shirt",
        "description": "A shirt",
        "payload": "order-7",
        "currency": "USD",
        "prices": [{"label": "Shirt", "amount": 1500}, {"label": "Discount", "amount": -200}],
        "provider_token": "tok",
        "max_tip_amount": 500,
        "suggested_tip_amounts": [100, 300],
        "start_parameter": "shirt",
        "provider_data": '{"a": 1}',
        "photo_url": "https://a.example/shirt.jpg",
        "photo_size": 1000,
        "photo_width": 64,
        "photo_height": 64,
        "need_name": True,
        "need_phone_number": True,
        "need_email": True,
        "need_shipping_address": True,
        "send_phone_number_to_provider": True,
        "send_email_to_provider": True,
        "is_flexible": True,
    }
    assert call["send_options"] == {"disable_notification": True}
    assert call["reply_markup"] == {
        "type": "inline",
        "rows": [[{"text": "Pay $15", "pay": True}]],
    }


def test_received_pay_buttons_read_back():
    button = InlineKeyboardButton._from_dict({"text": "Pay", "pay": True})
    assert button.pay is True
    assert InlineKeyboardButton._from_dict({"text": "x", "url": "https://x"}).pay is None


def test_create_invoice_link_for_a_subscription():
    app, native = _client()
    link = run(
        app.create_invoice_link(
            "Club",
            "Monthly access",
            "club",
            "XTR",
            [LabeledPrice("Membership", 100)],
            subscription_period=2592000,
            business_connection_id="bc1",
        )
    )
    assert link == "https://t.me/$abc"
    assert native.last("create_invoice_link").args == {
        "invoice": {
            "title": "Club",
            "description": "Monthly access",
            "payload": "club",
            "currency": "XTR",
            "prices": [{"label": "Membership", "amount": 100}],
            "subscription_period": 2592000,
        },
        "business_connection_id": "bc1",
    }


def test_reply_invoice_replies_in_the_message_chat():
    app, native = _client()
    message = Message._from_dict(
        app, envelope("hi", chat_id=-1001, chat_type="supergroup", message_id=7)["message"]
    )
    run(message.reply_invoice("Plan", "A month", "plan-1", "XTR", STARS, provider_token=""))
    call = native.last("send_invoice")
    assert call["chat_id"] == -1001
    assert call["send_options"] == {"reply_to": {"message_id": 7, "message_thread_id": None}}
    assert call["invoice"]["provider_token"] == ""
