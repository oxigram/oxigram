"""Profile audios and personal chat messages past Pyrogram 2.0.106:
``Client.get_user_profile_audios`` and
``Client.get_user_personal_chat_messages``."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder, envelope
from oxigram.types import Audio, Message, UserProfileAudios
from test_message_effects import run

AUDIO = {
    "file_id": "audio-id",
    "file_unique_id": "audio-uid",
    "duration": 30,
    "performer": "Band",
    "title": "Song",
    "mime_type": "audio/mpeg",
    "file_size": 4200,
}


def _client(replies):
    app = oxigram.Client("t_profile_audios", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_user_profile_audios():
    app, native = _client({"get_user_profile_audios": {"total_count": 4, "audios": [AUDIO]}})
    result = run(app.get_user_profile_audios(42, offset=1, limit=1))
    assert native.last("get_user_profile_audios").args == {
        "user_id": 42,
        "offset": 1,
        "limit": 1,
    }
    assert isinstance(result, UserProfileAudios)
    assert result.total_count == 4
    assert isinstance(result.audios[0], Audio)
    assert (result.audios[0].performer, result.audios[0].title) == ("Band", "Song")


def test_get_user_profile_audios_defaults_and_empty():
    app, native = _client({"get_user_profile_audios": {"total_count": 0, "audios": []}})
    result = run(app.get_user_profile_audios(42))
    assert (native.last("get_user_profile_audios")["offset"], result.audios) == (0, [])
    assert native.last("get_user_profile_audios")["limit"] == 100


def test_get_user_personal_chat_messages():
    post = envelope("news", chat_id=-1001, chat_type="channel", message_id=9)["message"]
    app, native = _client({"get_personal_channel_history": [post]})
    messages = run(app.get_user_personal_chat_messages(42, 5))
    assert native.last("get_personal_channel_history").args == {"user_id": 42, "limit": 5}
    assert [type(m) for m in messages] == [Message]
    assert (messages[0].id, messages[0].text, messages[0].chat.id) == (9, "news", -1001)
