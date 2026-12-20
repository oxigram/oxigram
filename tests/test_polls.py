"""Polls past Pyrogram 2.0.106: entities, descriptions, several correct
options and the newer settings, options added after sending, the
option-added and option-deleted service messages, replies to an option, and
what the shims see of them."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageEntityType, MessageMediaType, MessageServiceType
from oxigram.types import Message, Poll

BLOCKQUOTE = {"type": "expandable_blockquote", "offset": 0, "length": 3}

POLL = {
    "v": 1,
    "id": "77",
    "question": "Tea?",
    "question_entities": [BLOCKQUOTE],
    "options": [
        {"text": "Yes", "voter_count": 2, "data": "MA", "persistent_id": "MA"},
        {
            "text": "Oui",
            "text_entities": [BLOCKQUOTE],
            "voter_count": 1,
            "data": "MQ",
            "persistent_id": "MQ",
            "added_by_user": {"v": 1, "id": 7},
            "addition_date": 1750000000,
        },
        {
            "text": "Ja",
            "voter_count": 0,
            "data": "Mg",
            "persistent_id": "Mg",
            "added_by_chat": {"v": 1, "id": -1009, "type": "channel", "title": "News"},
            "addition_date": 1750000001,
        },
    ],
    "total_voter_count": 3,
    "is_closed": False,
    "is_anonymous": True,
    "type": "quiz",
    "allows_multiple_answers": True,
    "correct_option_id": 0,
    "correct_option_ids": [0, 1],
    "allows_revoting": False,
    "members_only": True,
    "country_codes": ["BR"],
    "hide_results_until_closes": True,
    "shuffle_options": False,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_polls", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_poll_fields_past_pyrogram():
    _, msg = message(
        media="poll",
        poll=POLL,
        caption="Pick one",
        entities=[{"type": "bold", "offset": 0, "length": 4}],
    )
    assert msg.media is MessageMediaType.POLL
    poll = msg.poll
    assert poll.question_entities[0].type is MessageEntityType.EXPANDABLE_BLOCKQUOTE
    assert (poll.correct_option_id, poll.correct_option_ids) == (0, [0, 1])
    assert (poll.allows_revoting, poll.members_only, poll.country_codes) == (False, True, ["BR"])
    assert (poll.hide_results_until_closes, poll.shuffle_options) == (True, False)
    assert poll.description == "Pick one"
    assert poll.description_entities[0].type is MessageEntityType.BOLD
    assert msg.caption == "Pick one"

    yes, oui, ja = poll.options
    assert (yes.persistent_id, yes.added_by_user, yes.addition_date) == ("MA", None, None)
    assert oui.text_entities[0].type is MessageEntityType.EXPANDABLE_BLOCKQUOTE
    assert oui.added_by_user.id == 7
    assert oui.addition_date is not None
    assert ja.added_by_chat.id == -1009
    assert poll.json()["correct_option_ids"] == [0, 1]
    assert poll.options[1].json()["added_by_user"]["id"] == 7


def test_pyrogram_poll_json_is_unchanged():
    poll = Poll._from_dict({"id": "1", "question": "Q", "options": [{"text": "A", "data": "AA"}]})
    assert poll.json()["options"][0] == {"text": "A", "voter_count": 0, "data": "AA"}
    assert "question_entities" not in poll.json()


def test_reply_to_a_poll_option():
    _, msg = message(reply_to_message_id=5, reply_to_poll_option_id="MQ")
    assert msg.reply_to_poll_option_id == "MQ"


def test_poll_option_services():
    app, msg = message(
        service="poll_option_added",
        poll_option_added={
            "option_persistent_id": "Mw",
            "option_text": "Nein",
            "option_text_entities": [BLOCKQUOTE],
        },
    )
    assert msg.service is MessageServiceType.POLL_OPTION_ADDED
    added = msg.poll_option_added
    assert (added.option_persistent_id, added.option_text) == ("Mw", "Nein")
    assert added.option_text_entities[0].type is MessageEntityType.EXPANDABLE_BLOCKQUOTE
    assert added.poll_message is None
    assert asyncio.run(filters.poll_option_added(app, msg))

    app, msg = message(
        service="poll_option_deleted",
        poll_option_deleted={"option_persistent_id": "Mw", "option_text": "Nein"},
    )
    assert msg.service is MessageServiceType.POLL_OPTION_DELETED
    assert msg.poll_option_deleted.option_text_entities is None
    assert asyncio.run(filters.poll_option_deleted(app, msg))
    assert not asyncio.run(filters.poll_option_added(app, msg))


def test_the_shims_see_pyrogram_kinds():
    _, msg = message(
        pyrogram.Client,
        service="poll_option_added",
        poll_option_added={"option_persistent_id": "Mw", "option_text": "Nein"},
    )
    assert msg.service is None
    # the poll stays Pyrogram's, its new entity lists mapped as `entities` is
    _, msg = message(pyrogram.Client, media="poll", poll=POLL)
    assert msg.media is MessageMediaType.POLL
    assert msg.poll.correct_option_id == 0
    assert msg.poll.question_entities[0].type is MessageEntityType.BLOCKQUOTE
    assert msg.poll.options[1].text_entities[0].type is MessageEntityType.BLOCKQUOTE
