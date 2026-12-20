"""Telegram Stars past Pyrogram 2.0.106: the balance, the transactions and
their partners, refunds and subscription cancels."""

from __future__ import annotations

from datetime import datetime

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    PaidMediaPreview,
    RevenueWithdrawalStateSucceeded,
    StarAmount,
    StarTransactions,
    TransactionPartnerAffiliateProgram,
    TransactionPartnerChat,
    TransactionPartnerFragment,
    TransactionPartnerOther,
    TransactionPartnerTelegramApi,
    TransactionPartnerUser,
)
from oxigram.utils import timestamp_to_datetime
from test_message_effects import run

ANN = {"v": 1, "id": 42, "first_name": "Ann"}


def _client(replies=None):
    app = oxigram.Client("t_stars", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def _transaction(n: int) -> dict:
    return {"id": f"t{n}", "amount": n, "nanostar_amount": None, "date": 100 + n}


def test_get_my_star_balance():
    app, native = _client({"get_my_star_balance": {"amount": 12, "nanostar_amount": 5}})
    balance = run(app.get_my_star_balance())
    assert isinstance(balance, StarAmount)
    assert (balance.amount, balance.nanostar_amount) == (12, 5)
    assert native.last("get_my_star_balance").args == {"business_connection_id": None}


def test_refund_and_subscription_edits():
    app, native = _client({"refund_star_payment": None, "edit_user_star_subscription": True})
    assert run(app.refund_star_payment(42, "charge-1")) is True
    assert native.last("refund_star_payment").args == {
        "user_id": 42,
        "telegram_payment_charge_id": "charge-1",
    }
    assert run(app.edit_user_star_subscription(42, "charge-2", is_canceled=True)) is True
    assert native.last("edit_user_star_subscription").args == {
        "user_id": 42,
        "telegram_payment_charge_id": "charge-2",
        "is_canceled": True,
    }


def test_transactions_skip_offset_across_pages():
    pages = {
        "": {"transactions": [_transaction(n) for n in range(1, 4)], "next_offset": "p2"},
        "p2": {"transactions": [_transaction(n) for n in range(4, 6)], "next_offset": "p3"},
        "p3": {"transactions": [_transaction(6)], "next_offset": None},
    }
    app, native = _client({"get_star_transactions": lambda args: pages[args["offset"]]})
    result = run(app.get_star_transactions(offset=2, limit=3))
    assert isinstance(result, StarTransactions)
    assert [t.id for t in result.transactions] == ["t3", "t4", "t5"]
    asked = [(call["offset"], call["limit"]) for call in native.calls]
    assert asked == [("", 5), ("p2", 2)]

    native.calls.clear()
    result = run(app.get_star_transactions())
    assert [t.id for t in result.transactions] == [f"t{n}" for n in range(1, 7)]
    assert [call["limit"] for call in native.calls] == [100, 97, 95]


def test_transaction_partners_parse():
    chat = {"v": 1, "id": -1001, "type": "channel", "title": "News"}
    gift = {"v": 1, "id": "5", "star_count": 15}
    transactions = [
        {
            **_transaction(50),
            "source": {
                "type": "user",
                "transaction_type": "paid_media_payment",
                "user": ANN,
                "paid_media": [{"type": "preview", "width": 1, "height": 2}],
                "paid_media_payload": "pm",
                "affiliate": {
                    "affiliate_user": {"v": 1, "id": 7, "first_name": "Bo"},
                    "affiliate_chat": None,
                    "commission_per_mille": 100,
                    "amount": 5,
                },
            },
        },
        {**_transaction(1), "receiver": {"type": "chat", "chat": chat, "gift": gift}},
        {
            **_transaction(2),
            "source": {
                "type": "affiliate_program",
                "sponsor_user": ANN,
                "commission_per_mille": 200,
            },
        },
        {
            **_transaction(3),
            "receiver": {
                "type": "fragment",
                "withdrawal_state": {"type": "succeeded", "date": 200, "url": "https://f"},
            },
        },
        {**_transaction(4), "receiver": {"type": "telegram_api", "request_count": 30}},
        {**_transaction(5), "source": {"type": "other"}},
    ]
    app, _ = _client({"get_star_transactions": {"transactions": transactions, "next_offset": None}})
    sale, gift_sent, commission, withdrawal, api, other = run(
        app.get_star_transactions()
    ).transactions

    assert sale.date == timestamp_to_datetime(150)
    assert isinstance(sale.date, datetime)
    assert sale.receiver is None
    partner = sale.source
    assert isinstance(partner, TransactionPartnerUser)
    assert (partner.type, partner.transaction_type) == ("user", "paid_media_payment")
    assert partner.user is not None and partner.user.first_name == "Ann"
    assert partner.paid_media_payload == "pm"
    assert partner.paid_media is not None
    assert isinstance(partner.paid_media[0], PaidMediaPreview)
    assert partner.affiliate is not None and partner.affiliate.affiliate_user is not None
    assert (partner.affiliate.affiliate_user.id, partner.affiliate.amount) == (7, 5)

    assert isinstance(gift_sent.receiver, TransactionPartnerChat)
    assert gift_sent.receiver.chat is not None and gift_sent.receiver.chat.id == -1001
    assert gift_sent.receiver.gift is not None and gift_sent.receiver.gift.star_count == 15

    assert isinstance(commission.source, TransactionPartnerAffiliateProgram)
    assert commission.source.commission_per_mille == 200

    assert isinstance(withdrawal.receiver, TransactionPartnerFragment)
    state = withdrawal.receiver.withdrawal_state
    assert isinstance(state, RevenueWithdrawalStateSucceeded)
    assert (state.type, state.url) == ("succeeded", "https://f")

    assert isinstance(api.receiver, TransactionPartnerTelegramApi)
    assert api.receiver.request_count == 30
    assert isinstance(other.source, TransactionPartnerOther)
