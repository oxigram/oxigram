from __future__ import annotations

import asyncio

import pytest
from conftest import envelope
from oxigram import Client, ContinuePropagation, filters
from oxigram.handlers import EditedMessageHandler, MessageHandler, RawUpdateHandler


def make_client(workers=1):
    app = Client("dispatcher_test", api_id=1, api_hash="h", workers=workers)
    return app


def process(app, envelope_dict):
    asyncio.run(app.dispatcher._process(envelope_dict))


# -- group semantics -------------------------------------------------------------


def test_first_match_wins_within_group():
    app = make_client()
    calls = []

    async def h1(client, message):
        calls.append("h1")

    async def h2(client, message):
        calls.append("h2")

    app.add_handler(MessageHandler(h1), 0)
    app.add_handler(MessageHandler(h2), 0)

    process(app, envelope("hello"))
    assert calls == ["h1"]


def test_all_groups_receive_the_update():
    app = make_client()
    calls = []

    async def g0(client, message):
        calls.append("g0")

    async def g1(client, message):
        calls.append("g1")

    async def g2(client, message):
        calls.append("g2")

    app.add_handler(MessageHandler(g0), 0)
    app.add_handler(MessageHandler(g1), 1)
    app.add_handler(MessageHandler(g2), 2)

    process(app, envelope("hello"))
    assert calls == ["g0", "g1", "g2"]


def test_group_ordering():
    app = make_client()
    calls = []

    def make_handler(g):
        async def h(client, message):
            calls.append(g)

        return h

    for group in (5, -1, 0):
        app.add_handler(MessageHandler(make_handler(group)), group)

    process(app, envelope("hello"))
    assert calls == [-1, 0, 5]


def test_filters_gate_the_handler():
    app = make_client()
    calls = []

    async def only_group_chats(client, message):
        calls.append(message.chat.id)

    app.add_handler(MessageHandler(only_group_chats, filters.group), 0)

    process(app, envelope("private message", chat_id=111, chat_type="private"))
    process(app, envelope("group message", chat_id=-100, chat_type="supergroup"))
    assert calls == [-100]  # only the group chat id passed


# -- propagation -------------------------------------------------------------------


def test_continue_propagation_skips_to_next_handler_in_group():
    app = make_client()
    calls = []

    async def first(client, message):
        calls.append("first")
        raise ContinuePropagation

    async def second(client, message):
        calls.append("second")

    async def other_group(client, message):
        calls.append("other")

    app.add_handler(MessageHandler(first), 0)
    app.add_handler(MessageHandler(second), 0)
    app.add_handler(MessageHandler(other_group), 1)

    process(app, envelope("hello"))
    assert calls == ["first", "second", "other"]


def test_continue_propagation_falls_through_to_next_group():
    app = make_client()
    calls = []

    async def first(client, message):
        calls.append("first")
        raise ContinuePropagation

    async def other_group(client, message):
        calls.append("other")

    app.add_handler(MessageHandler(first), 0)
    app.add_handler(MessageHandler(other_group), 1)

    process(app, envelope("hello"))
    assert calls == ["first", "other"]


def test_stop_propagation_ends_everything():
    app = make_client()
    calls = []

    async def first(client, message):
        calls.append("first")
        message.stop_propagation()

    async def second(client, message):
        calls.append("second")

    async def other_group(client, message):
        calls.append("other")

    app.add_handler(MessageHandler(first), 0)
    app.add_handler(MessageHandler(second), 0)
    app.add_handler(MessageHandler(other_group), 1)

    process(app, envelope("hello"))
    assert calls == ["first"]


def test_handler_exception_ends_group_but_not_others():
    app = make_client()
    calls = []

    async def boom(client, message):
        calls.append("boom")
        raise RuntimeError("handler exploded")

    async def same_group(client, message):
        calls.append("same_group")  # skipped: group ended

    async def other_group(client, message):
        calls.append("other")

    app.add_handler(MessageHandler(boom), 0)
    app.add_handler(MessageHandler(same_group), 0)
    app.add_handler(MessageHandler(other_group), 1)

    process(app, envelope("hello"))
    assert calls == ["boom", "other"]


# -- typed dispatch ------------------------------------------------------------------


def test_edited_messages_go_to_edited_handler():
    app = make_client()
    calls = []

    async def new_h(client, message):
        calls.append("new")

    async def edited_h(client, message):
        calls.append("edited")

    app.add_handler(MessageHandler(new_h), 0)
    app.add_handler(EditedMessageHandler(edited_h), 0)

    process(app, envelope("hello"))
    process(app, envelope("hello", update_type="edited_message"))
    assert calls == ["new", "edited"]


def test_raw_update_handler_receives_raw_tl_with_users_and_chats():
    from oxigram import raw

    app = make_client()
    seen = []

    async def raw_h(client, update, users, chats):
        seen.append((update, users, chats))

    async def unknown_type(client, message):
        seen.append("message-handler")  # must not fire

    app.add_handler(RawUpdateHandler(raw_h), 0)
    app.add_handler(MessageHandler(unknown_type), 0)

    status = raw.types.UpdateUserStatus(user_id=5, status=raw.types.UserStatusRecently())
    user = raw.types.User(id=5, first_name="Ann")
    channel = raw.types.Channel(
        id=77, title="C", photo=raw.types.ChatPhotoEmpty(), date=0, access_hash=1
    )
    process(
        app,
        {
            "v": 1,
            "type": "raw",
            "name": "raw",
            "raw": status.write(),
            "users": [user.write()],
            "chats": [channel.write()],
        },
    )
    ((update, users, chats),) = seen
    assert isinstance(update, raw.types.UpdateUserStatus)
    assert update.user_id == 5
    assert users[5].first_name == "Ann"
    assert chats[77].title == "C"


def test_new_messages_resolve_their_reply():
    """The update path populates `reply_to_message` (Pyrogram's replies=1):
    the client's message cache is consulted first, the native core's
    `get_messages` only on a miss."""
    from conftest import NativeRecorder
    from conftest import envelope as envelope_dict
    from test_get_messages import MessageStore, message_dict

    app = make_client()
    store = MessageStore(
        {7: message_dict(7, "a reply", reply_to=3), 3: message_dict(3, "original")}
    )
    native = NativeRecorder({"get_messages": store})
    object.__setattr__(app, "_client", native)
    received = []

    async def h(client, message):
        received.append(message)

    app.add_handler(MessageHandler(h), 0)

    # cache miss: the reply is fetched by the replying message's own id
    process(app, envelope_dict("a reply", message_id=7, reply_to_message_id=3))
    assert received[0].reply_to_message is not None
    assert received[0].reply_to_message.id == 3
    assert received[0].reply_to_message.text == "original"
    assert [(call.name, call.args) for call in native.calls] == [
        ("get_messages", {"chat_id": 111, "message_ids": None, "reply_to_message_ids": [7]})
    ]
    # the message itself was cached: a second look at the same envelope
    # resolves the reply without another fetch — and the *reply* now cached
    # means a reply to message 7 would not hit the wire either
    process(app, envelope_dict("a reply", message_id=7, reply_to_message_id=3))
    assert len(native.calls) == 1
    assert app.message_cache[(111, 7)] is received[1]


# -- registry -------------------------------------------------------------------------


def test_remove_handler():
    app = make_client()
    calls = []

    async def h(client, message):
        calls.append("h")

    handler = MessageHandler(h)
    app.add_handler(handler, 3)
    process(app, envelope("hello"))
    assert calls == ["h"]

    app.remove_handler(handler, 3)
    calls.clear()
    process(app, envelope("hello"))
    assert calls == []


def test_remove_missing_group_raises():
    app = make_client()
    with pytest.raises(ValueError):
        app.remove_handler(MessageHandler(lambda c, m: None), 7)


# -- update pump -----------------------------------------------------------------


def _pump_client(monkeypatch, feed):
    """A client whose native stream replays `feed`: batches of envelopes,
    exceptions to raise, then the `None` that ends the stream."""
    import oxigram.dispatcher

    monkeypatch.setattr(oxigram.dispatcher, "_PUMP_RETRY_MIN", 0)
    app = make_client()
    items = iter(feed)

    async def fetch_updates():
        item = next(items)
        if isinstance(item, BaseException):
            raise item
        return item

    app._fetch_updates = fetch_updates
    seen = []

    async def handler(client, message):
        seen.append(message.text)

    app.add_handler(MessageHandler(handler))
    return app, seen


def test_pump_survives_a_failing_fetch(monkeypatch):
    app, seen = _pump_client(
        monkeypatch,
        [[envelope("one"), envelope("two")], ConnectionError("drop"), [envelope("three")], None],
    )

    async def main():
        await app.dispatcher.start()
        await app.dispatcher.stop()

    asyncio.run(main())
    assert seen == ["one", "two", "three"]


def test_pump_stops_when_the_session_is_unauthorized(monkeypatch):
    from oxigram.errors import Unauthorized

    app, seen = _pump_client(monkeypatch, [[envelope("one")], Unauthorized(), [envelope("never")]])

    async def main():
        await app.dispatcher.start()
        await app.dispatcher.stop()

    asyncio.run(main())
    assert seen == ["one"]


def test_dispatcher_restarts_on_a_new_event_loop(monkeypatch):
    """`Client.run()` uses `asyncio.run`, so the queue must belong to the loop
    the dispatcher starts on, not the one alive at construction."""
    app, seen = _pump_client(monkeypatch, [[envelope("a")], None, [envelope("b")], None])

    async def cycle():
        await app.dispatcher.start()
        await app.dispatcher.stop()

    asyncio.run(cycle())
    asyncio.run(cycle())
    assert seen == ["a", "b"]


def test_on_raw_update_registers_on_instances_and_plugins():
    app = make_client()
    seen = []

    @app.on_raw_update(group=3)
    async def raw_handler(client, update, users, chats):
        seen.append(type(update).__name__)

    assert isinstance(app.dispatcher.groups[3][0], RawUpdateHandler)
    from oxigram import raw

    process(app, {**envelope("hi"), "raw": raw.types.UpdateConfig().write()})
    assert seen == ["UpdateConfig"]

    @Client.on_raw_update(1)
    async def plugin(client, update, users, chats): ...

    assert plugin.handlers == [(RawUpdateHandler, plugin, None, 1)]


def test_raw_tl_is_requested_only_while_a_raw_handler_is_registered():
    from conftest import NativeRecorder

    app = make_client()
    native = NativeRecorder({"next_updates": None})
    object.__setattr__(app, "_client", native)

    def fetch():
        asyncio.run(app._fetch_updates())
        return native.last("next_updates")["with_raw"]

    assert fetch() is False
    app.add_handler(MessageHandler(lambda c, m: None))
    assert fetch() is False
    handler = RawUpdateHandler(lambda c, u, users, chats: None)
    app.add_handler(handler, 2)
    assert fetch() is True
    app.remove_handler(handler, 2)
    assert fetch() is False


def test_raw_handlers_skip_envelopes_fetched_without_raw_tl():
    """An update fetched before the first raw handler was registered has no
    raw TL: raw handlers sit it out instead of getting ``None``."""
    app = make_client()
    seen = []

    async def raw_h(client, update, users, chats):
        seen.append("raw")

    async def message_h(client, message):
        seen.append(message.text)

    app.add_handler(RawUpdateHandler(raw_h), 0)
    app.add_handler(MessageHandler(message_h), 1)
    process(app, envelope("hi"))
    assert seen == ["hi"]


@pytest.mark.parametrize("sequential", [False, True])
def test_compose_starts_idles_and_stops_every_client(monkeypatch, sequential):
    import pyrogram
    from oxigram.client import base

    log = []

    class FakeClient:
        def __init__(self, name):
            self.name = name

        async def start(self):
            log.append(("start", self.name))

        async def stop(self):
            log.append(("stop", self.name))

    async def no_idle():
        log.append(("idle",))

    monkeypatch.setattr(base, "idle", no_idle)
    pyrogram.compose([FakeClient("a"), FakeClient("b")], sequential=sequential)
    assert log == [("start", "a"), ("start", "b"), ("idle",), ("stop", "a"), ("stop", "b")]
