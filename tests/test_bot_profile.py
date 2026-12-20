"""The bot's own profile past Pyrogram 2.0.106: name, descriptions and
profile photo."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import (
    BotDescription,
    BotName,
    BotShortDescription,
    InputProfilePhotoAnimated,
    InputProfilePhotoStatic,
)
from test_message_effects import run

INFO = {"name": "Helper", "about": "Short", "description": "Long"}


def _client(replies=None):
    app = oxigram.Client("t_bot_profile", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_set_my_name_and_descriptions_change_only_their_field():
    app, native = _client({"set_bot_info": True})
    assert run(app.set_my_name("Helper", language_code="en")) is True
    assert native.last("set_bot_info").args == {
        "language_code": "en",
        "name": "Helper",
        "about": None,
        "description": None,
    }
    run(app.set_my_description("Long"))
    assert native.last("set_bot_info").args == {
        "language_code": "",
        "name": None,
        "about": None,
        "description": "Long",
    }
    run(app.set_my_short_description("Short", "de"))
    assert native.last("set_bot_info").args == {
        "language_code": "de",
        "name": None,
        "about": "Short",
        "description": None,
    }


def test_set_my_name_without_a_name_removes_it():
    app, native = _client({"set_bot_info": True})
    run(app.set_my_name(language_code="en"))
    assert native.last("set_bot_info").args["name"] == ""


def test_get_my_name_and_descriptions():
    app, native = _client({"get_bot_info": INFO})
    name = run(app.get_my_name("en"))
    assert isinstance(name, BotName) and name.name == "Helper"
    assert native.last("get_bot_info").args == {"language_code": "en"}
    description = run(app.get_my_description())
    assert isinstance(description, BotDescription) and description.description == "Long"
    assert native.last("get_bot_info").args == {"language_code": ""}
    short = run(app.get_my_short_description())
    assert isinstance(short, BotShortDescription) and short.short_description == "Short"


def test_set_my_profile_photo(tmp_path):
    app, native = _client({"set_my_profile_photo": True})
    assert run(app.set_my_profile_photo(InputProfilePhotoStatic(b"jpeg")))
    assert native.last("set_my_profile_photo").args == {
        "photo": b"jpeg",
        "video": None,
        "main_frame_timestamp": None,
    }
    video = tmp_path / "v.mp4"
    video.write_bytes(b"mp4")
    run(app.set_my_profile_photo(InputProfilePhotoAnimated(str(video), main_frame_timestamp=1.5)))
    call = native.last("set_my_profile_photo").args
    assert (call["photo"], call["video"], call["main_frame_timestamp"]) == (None, str(video), 1.5)
    with pytest.raises(TypeError):
        run(app.set_my_profile_photo("photo.jpg"))  # type: ignore[arg-type]


def test_remove_my_profile_photo():
    app, native = _client({"remove_my_profile_photo": True})
    assert run(app.remove_my_profile_photo()) is True
    assert native.last("remove_my_profile_photo").args == {}
