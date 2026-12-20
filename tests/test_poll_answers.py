"""Poll answers (past Pyrogram 2.0.106, which left poll votes raw): a
user's new answer reaches on_poll_answer, never the poll handler; a shim's
client gets it as a raw update only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from oxigram import raw
from oxigram.handlers import PollAnswerHandler, PollHandler, RawUpdateHandler
from oxigram.types import PollAnswer

USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
ANSWER = {
    "type": "poll_answer",
    "poll_answer": {
        "poll_id": "99",
        "user": USER,
        "voter_chat": None,
        "option_ids": [1, 2],
        "option_persistent_ids": ["AQ", "Ag"],
    },
}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_poll_answers_reach_their_handler_only():
    app = oxigram.Client("t_polls", api_id=1, api_hash="h", workers=1)
    answers, polls = [], []

    @app.on_poll_answer()
    async def voted(client, answer):
        answers.append(answer)

    async def poll_changed(client, poll):
        polls.append(poll)

    app.add_handler(PollHandler(poll_changed), group=1)
    process(app, ANSWER)
    assert polls == []
    (answer,) = answers
    assert isinstance(answer, PollAnswer)
    assert (answer.poll_id, answer.user.id, answer.voter_chat) == ("99", 42, None)
    assert answer.option_ids == [1, 2]
    assert answer.option_persistent_ids == ["AQ", "Ag"]


def test_retracted_votes_by_chats():
    app = oxigram.Client("t_polls", api_id=1, api_hash="h", workers=1)
    seen = []

    async def voted(client, answer):
        seen.append(answer)

    app.add_handler(PollAnswerHandler(voted))
    chat = {"v": 1, "id": -1007, "type": "channel", "title": "News"}
    retracted = {**ANSWER["poll_answer"], "user": None, "voter_chat": chat}
    retracted.update(option_ids=[], option_persistent_ids=[])
    process(app, {"type": "poll_answer", "poll_answer": retracted})
    (answer,) = seen
    assert answer.user is None and answer.voter_chat.id == -1007
    assert answer.option_ids == []


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_polls", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def poll_changed(client, poll):
        seen.append(poll)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.PollHandler(poll_changed), group=1)
    process(app, ANSWER)
    assert len(seen) == 1  # the raw handler only; the poll handler as in Pyrogram
    assert not hasattr(pyrogram.handlers, "PollAnswerHandler")
