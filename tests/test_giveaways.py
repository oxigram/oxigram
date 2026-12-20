"""Giveaways and boosts, past Pyrogram 2.0.106: giveaway and winners media,
the giveaway and boost service messages, and what the shims see of them."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageMediaType, MessageServiceType
from oxigram.types import Message

CHANNEL = {"v": 1, "id": -1009, "type": "channel", "title": "News"}


def message(cls=oxigram.Client, **fields):
    app = cls("t_giveaways", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_giveaway_media():
    app, msg = message(
        media="giveaway",
        giveaway={
            "chats": [CHANNEL],
            "winners_selection_date": 1750000000,
            "winner_count": 3,
            "country_codes": ["BR"],
            "prize_star_count": 500,
        },
    )
    assert msg.media is MessageMediaType.GIVEAWAY
    assert msg.giveaway is not None
    assert msg.giveaway.chats[0].id == -1009
    assert (msg.giveaway.winner_count, msg.giveaway.prize_star_count) == (3, 500)
    assert msg.giveaway.winners_selection_date is not None
    assert asyncio.run(filters.giveaway(app, msg))
    assert asyncio.run(filters.media(app, msg))


def test_giveaway_winners_media():
    _, msg = message(
        media="giveaway_winners",
        giveaway_winners={
            "chat": CHANNEL,
            "giveaway_message_id": 5,
            "winner_count": 2,
            "winners": [{"v": 1, "id": 7}, {"v": 1, "id": 8}],
            "premium_subscription_month_count": 3,
        },
    )
    assert msg.media is MessageMediaType.GIVEAWAY_WINNERS
    winners = msg.giveaway_winners
    assert [user.id for user in winners.winners] == [7, 8]
    assert (winners.giveaway_message_id, winners.premium_subscription_month_count) == (5, 3)


def test_giveaway_and_boost_services():
    app, msg = message(service="boost_added", boost_added={"boost_count": 4})
    assert msg.service is MessageServiceType.BOOST_ADDED
    assert msg.boost_added.boost_count == 4
    assert asyncio.run(filters.boost_added(app, msg))

    _, msg = message(service="giveaway_created", giveaway_created={"prize_star_count": 50})
    assert msg.service is MessageServiceType.GIVEAWAY_CREATED
    assert msg.giveaway_created.prize_star_count == 50

    _, msg = message(
        service="giveaway_completed",
        giveaway_completed={"winner_count": 2, "unclaimed_prize_count": 1},
    )
    assert msg.service is MessageServiceType.GIVEAWAY_COMPLETED
    assert (msg.giveaway_completed.winner_count, msg.giveaway_completed.giveaway_message) == (
        2,
        None,
    )


def test_the_shims_see_no_new_kinds():
    _, msg = message(pyrogram.Client, service="boost_added", boost_added={"boost_count": 4})
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        media="giveaway",
        giveaway={"chats": [], "winner_count": 1},
    )
    assert msg.media is None
