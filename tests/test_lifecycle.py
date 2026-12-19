"""Pyrogram's split lifecycle: connect, initialize, terminate, disconnect,
and start/stop/restart built from them, against a stand-in native core."""

from __future__ import annotations

import asyncio
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, bridge


class _Native:
    """A native module whose `PyClient` is a recorder."""

    def __init__(self, authorized=True):
        self.clients = []
        self.authorized = authorized

    def PyClient(self, api_id, api_hash, session_path, **params):
        self.params = params
        recorder = NativeRecorder(
            {
                "is_authorized": self.authorized,
                "get_me": json.dumps({"v": 1, "id": 7, "first_name": "Bot", "is_bot": True}),
                "next_update": None,
            }
        )
        recorder.session_path = session_path
        self.clients.append(recorder)
        return recorder


@pytest.fixture
def native(monkeypatch):
    fake = _Native()
    monkeypatch.setattr(bridge, "load_native", lambda: fake)
    return fake


def make_client(tmp_path):
    return Client("t_life", api_id=1, api_hash="h", workers=1, workdir=str(tmp_path))


def test_the_split_lifecycle(native, tmp_path):
    app = make_client(tmp_path)

    async def main():
        assert await app.connect() is True
        assert app.is_connected and not app.is_initialized
        (core,) = native.clients
        assert core.session_path.endswith("t_life.oxigram.session")
        with pytest.raises(ConnectionError):
            await app.connect()

        await app.initialize()
        assert app.is_initialized
        assert core.last("start_updates").args == {"catch_up": True}
        with pytest.raises(ConnectionError):
            await app.initialize()
        with pytest.raises(ConnectionError, match="initialized"):
            await app.disconnect()

        await app.terminate()
        assert not app.is_initialized
        assert core.last("stop").args == {"updates_only": True}
        with pytest.raises(ConnectionError):
            await app.terminate()

        await app.disconnect()
        assert not app.is_connected
        assert core.last("stop").args == {"updates_only": False}
        with pytest.raises(ConnectionError):
            await app.disconnect()

    asyncio.run(main())


def test_initialize_needs_a_connection(tmp_path):
    app = make_client(tmp_path)
    with pytest.raises(ConnectionError, match="disconnected"):
        asyncio.run(app.initialize())


def test_start_stop_and_restart_compose_the_steps(native, tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        assert app.is_initialized
        assert app.me.id == 7
        await app.restart()
        assert app.is_initialized
        await app.stop()
        assert not app.is_connected

    asyncio.run(main())
    assert len(native.clients) == 2
    for core in native.clients:
        assert [c.args for c in core.calls if c.name == "stop"] == [
            {"updates_only": True},
            {"updates_only": False},
        ]


def test_stop_transmission_aborts_a_download(tmp_path):
    from oxigram import StopTransmission

    app = make_client(tmp_path)
    native = NativeRecorder({"download_chunk": b"x" * 524288})
    object.__setattr__(app, "_client", native)
    seen = []

    def progress(current, total):
        seen.append(current)
        app.stop_transmission()

    result = asyncio.run(app.download_media("AgACAgIAAx0", progress=progress, in_memory=True))
    assert result is None
    assert seen == [524288]
    with pytest.raises(StopTransmission):
        app.stop_transmission()


def test_connection_settings_reach_the_core(native, tmp_path):
    app = Client(
        "t_life",
        api_id=1,
        api_hash="h",
        workdir=str(tmp_path),
        device_model="Bot Box",
        app_version="1.2",
        lang_code="PT",
        ipv6=True,
        sleep_threshold=30,
    )
    asyncio.run(app.connect())
    assert native.params == {
        "device_model": "Bot Box",
        "system_version": Client.SYSTEM_VERSION,
        "app_version": "1.2",
        "lang_code": "pt",
        "ipv6": True,
        "sleep_threshold": 30,
    }

    defaults = make_client(tmp_path)
    asyncio.run(defaults.connect())
    assert native.params["app_version"].startswith("Oxigram ")
    assert native.params["sleep_threshold"] == 10
