"""Payment updates (past Pyrogram 2.0.106): pre-checkout and shipping
queries with their answers, and paid media purchases; a shim's client gets
them as raw updates only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import NativeRecorder
from oxigram import raw
from oxigram.handlers import (
    PreCheckoutQueryHandler,
    PurchasedPaidMediaHandler,
    RawUpdateHandler,
    ShippingQueryHandler,
)
from oxigram.types import (
    LabeledPrice,
    PaidMediaPurchased,
    PreCheckoutQuery,
    ShippingOption,
    ShippingQuery,
)

USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
ADDRESS = {
    "country_code": "US",
    "state": "IL",
    "city": "Springfield",
    "street_line1": "1 Main St",
    "street_line2": "",
    "post_code": "62701",
}
CHECKOUT = {
    "type": "pre_checkout_query",
    "pre_checkout_query": {
        "id": "77",
        "from_user": USER,
        "currency": "USD",
        "total_amount": 145,
        "invoice_payload": "order-1",
        "shipping_option_id": "post",
        "order_info": {"name": "Alice", "shipping_address": ADDRESS},
    },
}
SHIPPING = {
    "type": "shipping_query",
    "shipping_query": {
        "id": "78",
        "from_user": USER,
        "invoice_payload": "order-2",
        "shipping_address": ADDRESS,
    },
}
PURCHASE = {
    "type": "purchased_paid_media",
    "purchased_paid_media": {"from_user": USER, "paid_media_payload": "pack-1"},
}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def client():
    app = oxigram.Client("t_payments", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_pre_checkout_queries_reach_their_handler_and_answer():
    app, native = client()
    seen = []

    @app.on_pre_checkout_query()
    async def checkout(client, query):
        seen.append(query)
        await query.answer(False, error_message="Sold out")

    process(app, CHECKOUT)
    (query,) = seen
    assert isinstance(query, PreCheckoutQuery)
    assert (query.id, query.from_user.id, query.currency, query.total_amount) == (
        "77",
        42,
        "USD",
        145,
    )
    assert (query.invoice_payload, query.shipping_option_id) == ("order-1", "post")
    assert query.order_info.name == "Alice"
    assert query.order_info.shipping_address.city == "Springfield"
    call = native.last("answer_pre_checkout_query")
    assert (call["query_id"], call["ok"], call["error_message"]) == (77, False, "Sold out")


def test_shipping_queries_reach_their_handler_and_answer():
    app, native = client()
    seen = []

    async def shipping(client, query):
        seen.append(query)
        await query.answer(True, [ShippingOption("post", "Post", [LabeledPrice("Post", 500)])])

    app.add_handler(ShippingQueryHandler(shipping))
    process(app, SHIPPING)
    (query,) = seen
    assert isinstance(query, ShippingQuery)
    assert (query.id, query.invoice_payload) == ("78", "order-2")
    assert query.shipping_address.country_code == "US"
    call = native.last("answer_shipping_query")
    assert (call["query_id"], call["ok"]) == (78, True)
    assert call["shipping_options"] == [
        {"id": "post", "title": "Post", "prices": [{"label": "Post", "amount": 500}]}
    ]


def test_purchases_reach_their_handler():
    app, _ = client()
    seen = []

    async def purchased(client, purchase):
        seen.append(purchase)

    app.add_handler(PurchasedPaidMediaHandler(purchased))
    app.add_handler(PreCheckoutQueryHandler(purchased), group=1)
    process(app, PURCHASE)
    (purchase,) = seen
    assert isinstance(purchase, PaidMediaPurchased)
    assert (purchase.from_user.id, purchase.paid_media_payload) == (42, "pack-1")


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_payments", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def other(client, update):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.CallbackQueryHandler(other), group=1)
    app.add_handler(pyrogram.handlers.InlineQueryHandler(other), group=2)
    for update in (CHECKOUT, SHIPPING, PURCHASE):
        process(app, update)
    assert len(seen) == 3  # the raw handler, once each
    assert not hasattr(pyrogram.handlers, "PreCheckoutQueryHandler")
