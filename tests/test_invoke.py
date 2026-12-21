"""`Client.invoke`: Pyrogram's retries, timeout and flood-wait sleeping."""

from __future__ import annotations

import asyncio
import inspect
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, errors
from oxigram._oxigram import OxigramError
from oxigram.raw import functions, types

PONG = types.Pong(msg_id=1, ping_id=2)


def _rpc(code: int, name: str, value: int | None = None) -> OxigramError:
    return OxigramError(json.dumps({"kind": "rpc", "code": code, "name": name, "value": value}))


def _client(*outcomes, sleep_threshold: int = 10) -> tuple[Client, NativeRecorder]:
    """A client whose raw_invoke goes through ``outcomes`` in order: an
    exception is raised, anything else answers with a Pong."""
    pending = list(outcomes)

    def raw_invoke(params):
        outcome = pending.pop(0) if pending else None
        if isinstance(outcome, BaseException):
            raise outcome
        return PONG.ID, PONG.write()[4:]

    app = Client("t_invoke", api_id=1, api_hash="h", sleep_threshold=sleep_threshold)
    native = NativeRecorder({"raw_invoke": raw_invoke})
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.fixture
def sleeps(monkeypatch):
    """The delays invoke sleeps, recorded instead of slept."""
    slept: list[float] = []
    real_sleep = asyncio.sleep

    async def sleep(delay, *args, **kwargs):
        slept.append(delay)
        await real_sleep(0)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    return slept


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _calls(native: NativeRecorder) -> int:
    return sum(call.name == "raw_invoke" for call in native.calls)


def test_short_flood_waits_are_slept_through(sleeps):
    app, native = _client(_rpc(420, "FLOOD_WAIT", 3))
    assert run(app.invoke(functions.Ping(ping_id=2))).ping_id == 2
    assert sleeps == [3]
    assert _calls(native) == 2


def test_flood_waits_over_the_threshold_raise(sleeps):
    app, _ = _client(_rpc(420, "FLOOD_WAIT", 30))
    with pytest.raises(errors.FloodWait):
        run(app.invoke(functions.Ping(ping_id=2)))
    app, _ = _client(_rpc(420, "FLOOD_WAIT", 30))
    assert run(app.invoke(functions.Ping(ping_id=2), sleep_threshold=60))
    assert sleeps == [30]


def test_server_errors_and_dropped_connections_are_retried(sleeps):
    dropped = OxigramError(json.dumps({"kind": "dropped", "message": "closed"}))
    app, native = _client(_rpc(-500, "NEW_THING"), dropped, _rpc(-503, "Timeout"))
    assert run(app.invoke(functions.Ping(ping_id=2)))
    assert _calls(native) == 4


def test_retries_run_out(sleeps):
    app, native = _client(*[_rpc(500, "NEW_THING")] * 3)
    with pytest.raises(errors.InternalServerError):
        run(app.invoke(functions.Ping(ping_id=2), retries=2))
    assert _calls(native) == 3


def test_bad_requests_are_not_retried(sleeps):
    app, native = _client(_rpc(400, "PEER_ID_INVALID"))
    with pytest.raises(errors.PeerIdInvalid):
        run(app.invoke(functions.Ping(ping_id=2)))
    assert _calls(native) == 1


def test_timeout():
    class Silent:
        async def raw_invoke(self, request):
            await asyncio.Event().wait()

    app = Client("t_invoke", api_id=1, api_hash="h")
    object.__setattr__(app, "_client", Silent())
    with pytest.raises(TimeoutError):
        run(app.invoke(functions.Ping(ping_id=2), retries=0, timeout=0.01))


def test_invoke_needs_a_started_client():
    app = Client("t_invoke", api_id=1, api_hash="h")
    with pytest.raises(ConnectionError):
        run(app.invoke(functions.Ping(ping_id=2)))


def test_the_peers_of_a_reply_are_cached_as_in_pyrogram():
    """Pyrogram caches every raw reply's users and chats, so an old bot can
    resolve a peer it only met in an `invoke` reply; through the shim too."""
    from pyrogram import Client as LegacyClient
    from pyrogram.raw import types as legacy_types

    user = legacy_types.User(id=42, access_hash=7, first_name="Ann")
    channel = legacy_types.Channel(
        id=1001, title="News", photo=legacy_types.ChatPhotoEmpty(), date=0, access_hash=9
    )
    reply = legacy_types.contacts.ResolvedPeer(
        peer=legacy_types.PeerUser(user_id=42), users=[user], chats=[channel]
    )

    app = LegacyClient("t_invoke", api_id=1, api_hash="h")
    native = NativeRecorder({"raw_invoke": (reply.ID, reply.write()[4:])})
    object.__setattr__(app, "_client", native)
    result = run(app.invoke(functions.contacts.ResolveUsername(username="ann")))

    assert result.users[0].access_hash == 7
    assert native.last("ingest_raw_peers").args == {
        "users": [user.write()],
        "chats": [channel.write()],
    }


def test_a_reply_without_peers_caches_nothing():
    app, native = _client()
    run(app.invoke(functions.Ping(ping_id=2)))
    assert not any(call.name == "ingest_raw_peers" for call in native.calls)


def _vector(*items: bytes) -> bytes:
    return len(items).to_bytes(4, "little", signed=True) + b"".join(items)


def test_vector_replies_are_lists_and_their_peers_are_cached():
    """users.GetUsers answers with a bare Vector<User>: it comes back as a
    list of users, and those users reach the peer cache."""
    from oxigram.raw.core import read_object

    ann = types.User(id=42, access_hash=7, first_name="Ann")
    bob = types.User(id=43, access_hash=8, first_name="Bob")
    app = Client("t_invoke", api_id=1, api_hash="h")
    native = NativeRecorder({"raw_invoke": (0x1CB5C415, _vector(ann.write(), bob.write()))})
    object.__setattr__(app, "_client", native)

    query = functions.users.GetUsers(id=[types.InputUserSelf()])
    result = run(app.invoke(query))
    assert [user.first_name for user in result] == ["Ann", "Bob"]
    assert native.last("ingest_raw_peers").args == {
        "users": [ann.write(), bob.write()],
        "chats": [],
    }

    # without the return type, items are inferred as Pyrogram does
    assert read_object(0x1CB5C415, _vector(ann.write()))[0].first_name == "Ann"
    ints = _vector((5).to_bytes(4, "little"), (6).to_bytes(4, "little"))
    assert read_object(0x1CB5C415, ints) == [5, 6]
    longs = _vector((2**40).to_bytes(8, "little"))
    assert read_object(0x1CB5C415, longs) == [2**40]
    assert read_object(0x1CB5C415, _vector()) == []
    # with it, 4-byte items that are not ints
    flags = _vector((0x997275B5).to_bytes(4, "little"), (0xBC799737).to_bytes(4, "little"))
    assert read_object(0x1CB5C415, flags, "Vector<Bool>") == [True, False]
