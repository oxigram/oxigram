"""The plugin system: hybrid class decorators and the plugins loader."""

from __future__ import annotations

import asyncio
import sys

import pytest
from conftest import envelope
from oxigram import Client, filters


@pytest.fixture(autouse=True)
def plugin_package(tmp_path, monkeypatch):
    """A plugins package with three modules, importable as `bot_plugins`."""
    pkg = tmp_path / "bot_plugins"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")

    (pkg / "start.py").write_text(
        "from oxigram import Client, filters\n"
        "\n"
        "@Client.on_message(filters.command('start'))\n"
        "async def start(client, message):\n"
        "    await message.reply_text('started')\n",
        encoding="utf-8",
    )
    (pkg / "excluded.py").write_text(
        "from oxigram import Client\n"
        "\n"
        "@Client.on_message()\n"
        "async def never(client, message):\n"
        "    await message.reply_text('never')\n",
        encoding="utf-8",
    )
    (pkg / "sub").mkdir()
    (pkg / "sub" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "sub" / "panel.py").write_text(
        "from oxigram import Client, filters\n"
        "\n"
        "@Client.on_message(filters.command('panel'), group=3)\n"
        "async def panel(client, message):\n"
        "    await message.reply_text('panel')\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop("bot_plugins", None)
    sys.modules.pop("bot_plugins.sub", None)
    yield
    for name in list(sys.modules):
        if name.startswith("bot_plugins"):
            sys.modules.pop(name, None)


def make_client(**kwargs):
    return Client(
        "t_plugins",
        api_id=1,
        api_hash="h",
        plugins=kwargs.pop("plugins", {"root": "bot_plugins", "exclude": ["excluded"]}),
        **kwargs,
    )


def test_class_level_decorator_attaches_handlers():
    from bot_plugins.sub.panel import panel

    assert hasattr(panel, "handlers")
    assert len(panel.handlers) == 1
    _, func, _flt, group = panel.handlers[0]
    assert func is panel
    assert group == 3


def test_loader_registers_handlers_and_skips_excluded():
    app = make_client()
    app.load_plugins()

    assert 3 in app.dispatcher.groups  # group=3 from sub/panel.py
    group0 = app.dispatcher.groups[0]
    names = [handler.callback.__name__ for handler in group0]
    assert "start" in names
    assert "never" not in names  # module excluded by leaf name


def test_loader_without_config_is_a_noop():
    app = make_client(plugins=None)
    assert app.load_plugins() == 0


def test_hybrid_decorator_on_instance_registers_immediately():
    app = make_client()
    calls = []

    @app.on_message(filters.command("hi"))
    async def hi(client, message):
        calls.append(message.text)

    assert app.dispatcher.groups[0][0].callback is hi

    asyncio.run(app.dispatcher._process(envelope("/hi")))
    assert calls == ["/hi"]


def test_class_level_decorator_without_positional_arguments():
    """`@Client.on_message(group=-1)` — the style EduuRobot's chats.py uses."""
    from oxigram import Client as C

    @C.on_message(group=-1)
    async def catch_all(client, message):
        pass

    _, func, flt, group = catch_all.handlers[0]  # type: ignore[attr-defined]
    assert func is catch_all
    assert flt is None
    assert group == -1
