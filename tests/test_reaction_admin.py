"""Removing other members' reactions, past Pyrogram 2.0.106."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from test_message_effects import run


def _client():
    app = oxigram.Client("t_reaction_admin", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"delete_participant_reaction": True, "delete_participant_reactions": True}
    )
    object.__setattr__(app, "_client", native)
    return app, native


def test_delete_message_reaction_of_a_user_or_a_chat():
    app, native = _client()
    assert run(app.delete_message_reaction(-1001, 5, user_id=42)) is True
    assert native.last("delete_participant_reaction").args == {
        "chat_id": -1001,
        "message_id": 5,
        "participant_id": 42,
    }
    run(app.delete_message_reaction(-1001, 5, actor_chat_id=-1002))
    assert native.last("delete_participant_reaction").args["participant_id"] == -1002
    with pytest.raises(ValueError):
        run(app.delete_message_reaction(-1001, 5))
    with pytest.raises(ValueError):
        run(app.delete_message_reaction(-1001, 5, user_id=1, actor_chat_id=-1002))


def test_delete_all_message_reactions():
    app, native = _client()
    assert run(app.delete_all_message_reactions(-1001, user_id=42)) is True
    assert native.last("delete_participant_reactions").args == {
        "chat_id": -1001,
        "participant_id": 42,
    }
    run(app.delete_all_message_reactions(-1001, actor_chat_id=-1002))
    assert native.last("delete_participant_reactions").args["participant_id"] == -1002
    with pytest.raises(ValueError):
        run(app.delete_all_message_reactions(-1001))
