"""Pyrogram's split lifecycle: connect, initialize, terminate, disconnect,
and start/stop/restart built from them, against a stand-in native core."""

from __future__ import annotations

import asyncio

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
                "get_me": {"v": 1, "id": 7, "first_name": "Bot", "is_bot": True},
                "next_updates": None,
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
        assert core.session_path.endswith("t_life.session")
        with pytest.raises(ConnectionError):
            await app.connect()

        await app.initialize()
        assert app.is_initialized
        assert core.last("start_updates").args == {"catch_up": False}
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


def test_catch_up_is_opt_in(native, tmp_path):
    app = Client("t_life", api_id=1, api_hash="h", workers=1, workdir=str(tmp_path), catch_up=True)

    async def main():
        await app.connect()
        await app.initialize()
        assert native.clients[0].last("start_updates").args == {"catch_up": True}
        await app.terminate()
        await app.disconnect()

    asyncio.run(main())


def test_initialize_needs_a_connection(tmp_path):
    app = make_client(tmp_path)
    with pytest.raises(ConnectionError, match="disconnected"):
        app.initialize()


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

    result = app.download_media("AgACAgIAAx0", progress=progress, in_memory=True)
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
    app.connect()
    assert native.params == {
        "device_model": "Bot Box",
        "system_version": Client.SYSTEM_VERSION,
        "app_version": "1.2",
        "lang_code": "pt",
        "ipv6": True,
        "sleep_threshold": 30,
        "proxy_url": None,
        "test_mode": False,
        "session_string": None,
    }

    defaults = make_client(tmp_path)
    defaults.connect()
    assert native.params["app_version"].startswith("oxigram ")
    assert native.params["sleep_threshold"] == 10


def test_socks5_proxies_reach_the_core(native, tmp_path):
    proxy = {
        "scheme": "SOCKS5",
        "hostname": "proxy.example",
        "port": 1080,
        "username": "me",
        "password": "p@ss",
    }
    app = Client("t_life", api_id=1, api_hash="h", workdir=str(tmp_path), proxy=proxy)
    app.connect()
    assert native.params["proxy_url"] == "socks5://me:p%40ss@proxy.example:1080"

    ipv6 = {"scheme": "socks5", "hostname": "::1", "port": 9050}
    app = Client("t_life2", api_id=1, api_hash="h", workdir=str(tmp_path), proxy=ipv6)
    app.connect()
    assert native.params["proxy_url"] == "socks5://[::1]:9050"


def test_test_mode_reaches_the_core(native, tmp_path):
    app = Client("t_life", api_id=1, api_hash="h", workdir=str(tmp_path), test_mode=True)
    assert app.test_mode is True
    app.connect()
    assert native.params["test_mode"] is True


def test_other_proxy_schemes_are_ignored_as_before(native, tmp_path, caplog):
    proxy = {"scheme": "http", "hostname": "proxy.example", "port": 8080}
    app = Client("t_life", api_id=1, api_hash="h", workdir=str(tmp_path), proxy=proxy)
    app.connect()
    assert native.params["proxy_url"] is None
    assert "only socks5" in caplog.text


def test_restart_does_not_register_plugins_twice(native, tmp_path, monkeypatch):
    """Plugins load on every start; a restart replaces the handlers the last
    start loaded instead of adding them again, and keeps the ones added by
    hand."""
    import sys

    from oxigram.handlers import MessageHandler

    package = tmp_path / "restart_plugins"
    package.mkdir()
    (package / "echo.py").write_text(
        "from oxigram import Client\n\n"
        "@Client.on_message()\n"
        "async def echo(client, message):\n"
        "    pass\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    app = Client(
        "t_life",
        api_id=1,
        api_hash="h",
        workers=1,
        workdir=str(tmp_path),
        plugins={"root": "restart_plugins"},
    )

    async def manual(client, message):
        pass

    def callbacks():
        return [h.callback.__name__ for group in app.dispatcher.groups.values() for h in group]

    async def main():
        await app.start()
        app.add_handler(MessageHandler(manual))
        assert callbacks() == ["echo", "manual"]
        await app.restart()
        assert callbacks() == ["manual", "echo"]
        await app.stop()

    try:
        asyncio.run(main())
    finally:
        for name in list(sys.modules):
            if name.startswith("restart_plugins"):
                sys.modules.pop(name)
