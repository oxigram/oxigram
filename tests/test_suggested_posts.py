"""Suggested posts and channel direct messages, past Pyrogram 2.0.106: a
message's suggested-post info and direct-messages topic, the suggested-post
service messages, and what the shims see."""

from __future__ import annotations

import asyncio
from datetime import datetime

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageServiceType
from oxigram.types import Chat, Message


def message(cls=oxigram.Client, **fields):
    app = cls("t_suggested_posts", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, **fields})
    return app, Message._from_dict(app, data)


def test_suggested_post_info():
    app, msg = message(
        text="Buy our stuff",
        suggested_post_info={
            "state": "pending",
            "price": {"currency": "XTR", "amount": 50},
            "send_date": 1750000000,
        },
    )
    info = msg.suggested_post_info
    assert info.state == "pending"
    assert (info.price.currency, info.price.amount) == ("XTR", 50)
    assert isinstance(info.send_date, datetime)
    assert asyncio.run(filters.suggested_post_info(app, msg))
    _, msg = message(text="hi")
    assert msg.suggested_post_info is None


def test_direct_messages_topics():
    app, msg = message(
        text="hello",
        direct_messages_topic={"topic_id": 4, "user": {"v": 1, "id": 4, "first_name": "Ann"}},
    )
    topic = msg.direct_messages_topic
    assert (topic.topic_id, topic.user.first_name) == (4, "Ann")
    assert asyncio.run(filters.direct_messages_topic(app, msg))
    chat = Chat._from_dict({"id": -1009, "type": "supergroup", "is_direct_messages": True})
    assert chat.is_direct_messages is True
    assert Chat._from_dict({"id": -1009, "type": "supergroup"}).is_direct_messages is None


def test_suggested_post_services():
    app, msg = message(
        service="suggested_post_approved",
        suggested_post_approved={
            "price": {"currency": "TON", "amount": 10**9},
            "send_date": 1750000000,
        },
    )
    assert msg.service is MessageServiceType.SUGGESTED_POST_APPROVED
    approved = msg.suggested_post_approved
    assert approved.price.currency == "TON"
    assert approved.send_date is not None
    assert approved.suggested_post_message is None
    assert asyncio.run(filters.suggested_post_approved(app, msg))

    app, msg = message(
        service="suggested_post_approval_failed",
        suggested_post_approval_failed={"price": {"currency": "XTR", "amount": 5}},
    )
    assert msg.service is MessageServiceType.SUGGESTED_POST_APPROVAL_FAILED
    assert msg.suggested_post_approval_failed.price.amount == 5
    assert asyncio.run(filters.suggested_post_approval_failed(app, msg))

    app, msg = message(service="suggested_post_declined", suggested_post_declined={"comment": "no"})
    assert msg.service is MessageServiceType.SUGGESTED_POST_DECLINED
    assert msg.suggested_post_declined.comment == "no"
    assert asyncio.run(filters.suggested_post_declined(app, msg))

    app, msg = message(
        service="suggested_post_paid",
        suggested_post_paid={
            "currency": "XTR",
            "star_amount": {"amount": 40, "nanostar_amount": 0},
        },
    )
    assert msg.service is MessageServiceType.SUGGESTED_POST_PAID
    paid = msg.suggested_post_paid
    assert (paid.currency, paid.amount, paid.star_amount.amount) == ("XTR", None, 40)
    assert paid.star_amount.nanostar_amount is None
    assert asyncio.run(filters.suggested_post_paid(app, msg))

    app, msg = message(
        service="suggested_post_refunded", suggested_post_refunded={"reason": "post_deleted"}
    )
    assert msg.service is MessageServiceType.SUGGESTED_POST_REFUNDED
    assert msg.suggested_post_refunded.reason == "post_deleted"
    assert asyncio.run(filters.suggested_post_refunded(app, msg))


def test_the_suggested_post_is_fetched_as_a_reply():
    app = oxigram.Client("t_suggested_posts", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(
        text=None,
        reply_to_message_id=7,
        service="suggested_post_declined",
        suggested_post_declined={"comment": None},
    )
    _, post = message(text="the post")
    app.message_cache[(data["chat"]["id"], 7)] = post
    msg = asyncio.run(Message._parse(app, data))
    assert msg.suggested_post_declined.suggested_post_message is post


def test_the_shims_see_no_new_kinds():
    _, msg = message(
        pyrogram.Client,
        service="suggested_post_refunded",
        suggested_post_refunded={"reason": "payment_refunded"},
    )
    assert msg.service is None
