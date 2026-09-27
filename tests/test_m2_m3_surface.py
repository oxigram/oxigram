"""The M2/M3 client surface without Telegram: argument marshaling of the
new send methods, the download naming rules, the auth-flow mapping, and
the coroutine-bridge `_call` (a mock native client stands in for the
core; everything real is ``test_live_telegram.py``)."""

from __future__ import annotations

import asyncio
import json

from oxigram import Client, errors, types


class MockNative:
    """The native core's method surface, as async functions returning
    canned JSON — the shape the coroutine bridge produces."""

    def __init__(self):
        self.calls: list[tuple] = []

    async def _record(self, name, *args):
        self.calls.append((name, *args))
        return getattr(self, f"_{name}")(*args)

    async def send_document(self, *args):
        return await self._record("send_document", *args)

    async def send_video(self, *args):
        return await self._record("send_video", *args)

    async def send_voice(self, *args):
        return await self._record("send_voice", *args)

    async def send_animation(self, *args):
        return await self._record("send_animation", *args)

    async def download_media(self, *args):
        return await self._record("download_media", *args)

    async def download_chunk(self, *args):
        return await self._record("download_chunk", *args)

    async def send_code(self, *args):
        return await self._record("send_code", *args)

    async def sign_in_user(self, *args):
        return await self._record("sign_in_user", *args)

    async def check_password(self, *args):
        return await self._record("check_password", *args)

    async def get_password_hint(self, *args):
        return await self._record("get_password_hint", *args)

    # canned replies ------------------------------------------------------

    def _send_document(self, *args):
        return json.dumps(
            {
                "v": 1,
                "id": 5,
                "text": None,
                "caption": "cap",
                "date": 1,
                "outgoing": True,
                "service": False,
                "chat": None,
                "from_user": None,
                "sender_chat": None,
                "reply_to_message_id": None,
                "media": "document",
                "document": {"file_name": "a.bin", "file_id": "F", "file_size": 1},
                "entities": None,
            }
        )

    _send_video = _send_document
    _send_voice = _send_document
    _send_animation = _send_document

    def _download_media(self, file_id, path=None):
        if path is None:
            return b"bytes"
        return path

    def _download_chunk(self, file_id, offset, size):
        # two chunks then EOF
        return b"x" * size if offset < 1 else b"ab"

    def _send_code(self, phone):
        return json.dumps({"phone_code_hash": "hash", "type": "app", "timeout": 60})

    def _sign_in_user(self, phone, hash_, code):
        if code == "bad":
            raise errors.PhoneCodeInvalid  # not raised by the mock's contract
        if code == "2fa":
            raise Exception("mock: session password needed")
        return json.dumps(
            {
                "status": "signed_in",
                "user": {"v": 1, "id": 42, "is_bot": False, "first_name": "A"},
            }
        )

    def _check_password(self, password):
        if password == "wrong":
            raise errors.PasswordHashInvalid
        return json.dumps({"v": 1, "id": 42, "is_bot": False, "first_name": "A"})

    async def get_password_hint(self, *args):  # noqa: F811 — not reached
        return "hint"


def _client() -> tuple[Client, MockNative]:
    app = Client("t_surface", api_id=1, api_hash="h", workers=1)
    native = MockNative()
    # stand the mocked core in for the started client
    object.__setattr__(app, "_client", native)
    return app, native


def _started(app: Client) -> Client:
    # `run` and friends need a loop; the mock needs no real start
    app.loop = asyncio.new_event_loop()
    return app


def test_send_document_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        message = await app.send_document(111, "file.bin", caption="cap", file_name="a.bin")
        assert isinstance(message, types.Message)
        assert isinstance(message.document, types.Document)
        name, chat_id, doc, _thumb, file_name, caption, _mode, _ents, force, *_ = native.calls[0]
        assert name == "send_document"
        assert chat_id == 111
        assert doc == "file.bin"  # not a path, not a URL: stays as given
        assert file_name == "a.bin"
        assert caption == "cap"
        assert force is False
        assert message.document.file_name == "a.bin"

    asyncio.run(main())


def test_send_document_parses_captions():
    app, native = _client()
    app = _started(app)

    async def main():
        await app.send_document(111, "f", caption="**bold**")
        entities = native.calls[0][7]
        assert json.loads(entities) == [{"type": "bold", "offset": 0, "length": 4}]

    asyncio.run(main())


def test_send_video_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        await app.send_video(
            111, b"bytes", duration=61.0, width=1280, height=720, supports_streaming=False
        )
        call = native.calls[0]
        assert call[0] == "send_video"
        # chat, video, caption, parse_mode, entities, spoiler, ttl, duration, w, h...
        assert call[1] == 111
        assert call[2] == b"bytes"
        assert call[3] == ""  # caption
        assert call[7] is None  # ttl
        assert call[8] == 61.0  # duration
        assert (call[9], call[10]) == (1280, 720)
        assert call[13] is False  # supports_streaming

    asyncio.run(main())


def test_download_media_in_memory_and_paths():
    app, native = _client()
    app = _started(app)

    async def main():
        data = await app.download_media("FILEID", in_memory=True)
        assert data.read() == b"bytes"
        assert native.calls[0] == ("download_media", "FILEID", None)

        path = await app.download_media("FILEID", file_name="out/thing.bin")
        assert path == "out/thing.bin"
        assert native.calls[1] == ("download_media", "FILEID", "out/thing.bin")

    asyncio.run(main())


def test_get_file_streams_chunks():
    app, _native = _client()
    app = _started(app)

    async def main():
        chunks = [chunk async for chunk in app.get_file("FILEID", chunk_size=4)]
        assert chunks == [b"xxxx", b"ab"]

    asyncio.run(main())


def test_auth_flow_maps_the_native_surface():
    app, native = _client()
    app = _started(app)

    async def main():
        sent_code = await app.send_code("+55 11 99999-9999")
        assert sent_code.phone_code_hash == "hash"
        # the phone number is stripped to its digits, Pyrogram-style
        assert native.calls[0] == ("send_code", "551199999-9999")

        user = await app.sign_in("551199999-9999", "hash", "12345")
        assert isinstance(user, types.User)
        assert user.id == 42

        user = await app.check_password("right")
        assert user.id == 42
        assert await app.get_password_hint() == "hint"

    asyncio.run(main())


def test_sign_in_maps_the_sign_up_required_status():
    app, native = _client()
    app = _started(app)

    async def main():
        native._sign_in_user = lambda *a: json.dumps(
            {"status": "sign_up_required", "terms": {"id": "1", "text": "read me"}}
        )
        result = await app.sign_in("55", "hash", "123")
        assert isinstance(result, types.TermsOfService)
        assert result.text == "read me"

        native._sign_in_user = lambda *a: json.dumps({"status": "sign_up_required", "terms": None})
        assert await app.sign_in("55", "hash", "123") is False

    asyncio.run(main())


def test_call_awaits_native_coroutines_and_plain_values():
    """The bridge accepts both generations: pyo3 awaitables (mocked as
    coroutines) and blocking results."""

    app, native = _client()
    app = _started(app)

    async def main():
        assert await app._call(native.download_media, "F", None) == b"bytes"

        def blocking():
            return "plain"

        assert await app._call(blocking) == "plain"

    asyncio.run(main())


def test_message_bound_reply_video():
    app, native = _client()
    app = _started(app)

    async def main():
        message = types.Message._from_dict(
            app,
            {
                "v": 1,
                "id": 9,
                "text": "hi",
                "caption": None,
                "chat": {"v": 1, "id": -100123, "type": "supergroup"},
                "media": False,
            },
        )
        await message.reply_video("clip.mp4", quote=True, duration=5)
        call = native.calls[0]
        assert call[0] == "send_video"
        assert call[1] == -100123
        assert call[8] == 5.0  # duration
        # quote=True in a supergroup: replies to the triggering message
        assert call[-2] == 9 or 9 in call

    asyncio.run(main())
