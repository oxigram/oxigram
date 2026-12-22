"""Synchronous use, as Pyrogram allows: awaited in a loop, driven to
completion in a script, handed to the client's loop from a handler
thread."""

from __future__ import annotations

import asyncio
import inspect

from conftest import NativeRecorder, envelope
from oxigram import Client, bridge, compose, idle, sync, types
from oxigram.handlers import MessageHandler

SENT = {"v": 1, "id": 9, "chat": {"v": 1, "id": 5, "type": "private"}, "text": "hi"}


def _client(**replies):
    app = Client("t_sync", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"send_message": SENT, **replies})
    object.__setattr__(app, "_client", native)
    return app, native


def test_methods_and_bound_methods_are_wrapped_aliases_kept():
    assert getattr(Client.send_message, "__oxigram_sync__", False)
    assert getattr(Client.get_chat_history, "__oxigram_sync__", False)
    assert getattr(types.Message.reply_text, "__oxigram_sync__", False)
    assert types.Message.reply is types.Message.reply_text


def test_inside_a_loop_calls_still_return_awaitables():
    app, native = _client()

    async def main():
        pending = app.send_message(5, "hi")
        assert inspect.iscoroutine(pending)
        return await pending

    assert asyncio.run(main()).id == 9
    assert native.last("send_message")["text"] == "hi"


def test_outside_a_loop_calls_run_to_completion():
    app, _ = _client(get_chat_history=lambda params: [] if params["offset_id"] else [SENT])
    message = app.send_message(5, "hi")
    assert isinstance(message, types.Message)
    assert message.id == 9
    # async generators become plain generators
    history = app.get_chat_history(5)
    assert not inspect.isasyncgen(history)
    assert [m.id for m in history] == [9]
    # bound methods of types too
    assert message.reply_text("again").id == 9


def test_a_plain_def_handler_can_call_methods_synchronously():
    app, native = _client()
    replies = []

    def handler(client, message):
        # runs in the dispatcher's executor thread, not in the loop
        replies.append(message.reply_text("pong"))

    app.add_handler(MessageHandler(handler))

    async def main():
        app.loop = asyncio.get_running_loop()
        await app.dispatcher._process(envelope("ping", chat_id=5))

    asyncio.run(main())
    (reply,) = replies
    assert isinstance(reply, types.Message)
    assert native.last("send_message")["text"] == "pong"


def test_with_starts_and_stops_synchronously(monkeypatch, tmp_path):
    recorder = NativeRecorder(
        {
            "is_authorized": True,
            "get_me": {"v": 1, "id": 7, "first_name": "Bot", "is_bot": True},
            "next_updates": None,
            "send_message": SENT,
        }
    )

    class Native:
        def PyClient(self, *args, **kwargs):
            return recorder

    monkeypatch.setattr(bridge, "load_native", lambda: Native())
    app = Client("t_with", api_id=1, api_hash="h", workers=1, workdir=str(tmp_path))
    with app as started:
        assert started is app
        assert app.is_initialized
        assert app.send_message(5, "hi").id == 9
    assert not app.is_connected


def test_idle_and_compose_are_synchronous_too(monkeypatch):
    from oxigram.client import base

    async def no_idle():
        return "idled"

    monkeypatch.setattr(base, "idle", no_idle)
    assert inspect.iscoroutinefunction(base.compose)
    assert getattr(idle, "__oxigram_sync__", False)
    assert getattr(compose, "__oxigram_sync__", False)
    assert compose([]) is None


def test_a_closed_shared_loop_is_replaced():
    first = sync._sync_loop()
    first.close()
    second = sync._sync_loop()
    assert second is not first
    assert not second.is_closed()
    assert sync._owner_loop((object(),)) is None


def test_run_drives_the_current_loop_not_a_fresh_one():
    """As Pyrogram's run(): work already bound to the thread's loop (a
    scheduler started before run(), say) runs, and a client started
    synchronously keeps handling updates on the loop it was started on."""
    app, _ = _client()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        fired = []
        loop.call_soon(fired.append, "scheduled")

        async def main():
            await asyncio.sleep(0)
            return asyncio.get_running_loop()

        ran_on = []
        app.run(_capture(main(), ran_on))
        assert ran_on == [loop]
        assert fired == ["scheduled"]

        # a client bound to another loop runs on its own
        own = asyncio.new_event_loop()
        app.loop = own
        app.run(_capture(main(), ran_on))
        assert ran_on == [loop, own]
        own.close()
    finally:
        asyncio.set_event_loop(None)
        loop.close()


async def _capture(coroutine, into):
    into.append(await coroutine)


def test_the_shared_loop_becomes_current_when_none_is():
    asyncio.set_event_loop(None)
    loop = sync._sync_loop()
    try:
        assert asyncio.get_event_loop() is loop
        assert sync._sync_loop() is loop
    finally:
        asyncio.set_event_loop(None)
