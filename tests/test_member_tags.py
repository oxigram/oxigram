"""Setting group members' tags, past Pyrogram 2.0.106."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder
from test_message_effects import run


def test_set_chat_member_tag_and_remove_it():
    app = oxigram.Client("t_member_tags", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"edit_chat_participant_rank": True})
    object.__setattr__(app, "_client", native)
    assert run(app.set_chat_member_tag(-1001, 42, "Mod")) is True
    assert native.last("edit_chat_participant_rank").args == {
        "chat_id": -1001,
        "user_id": 42,
        "rank": "Mod",
    }
    run(app.set_chat_member_tag(-1001, 42))
    assert native.last("edit_chat_participant_rank").args["rank"] == ""
