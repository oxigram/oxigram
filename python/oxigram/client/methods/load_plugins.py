"""`Client.load_plugins` — import plugin modules and register their handlers."""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

from ...handlers import DisconnectHandler

if TYPE_CHECKING:
    from .. import Client


def load_plugins(self: Client, config: dict | None = None) -> int:
    """Import plugin modules and register the handlers they define.

    Every module under the ``root`` package is imported, recursively, and each
    function decorated with a class-level decorator such as
    ``@Client.on_message(...)`` (rather than ``@app.on_message(...)``) is
    registered on this client, in the group the decorator named.
    :meth:`Client.initialize` calls this for the ``plugins`` the client was
    created with, so you rarely need to call it yourself.

    Args:
        config: Which plugins to load: a dict with ``"root"``, the importable
            name of the package holding them (such as ``"plugins"``), and
            optionally ``"exclude"``, a list of modules to skip, by full dotted
            name or by their last name part. Defaults to the client's
            ``plugins``.

    Returns:
        How many handlers were registered; ``0`` when there is no plugin
        configuration.

    Example:
        ```python
        # plugins/echo.py
        from oxigram import Client, filters


        @Client.on_message(filters.private)
        async def echo(client, message):
            await message.reply(message.text)


        # main.py: loaded automatically on start
        app = Client("my_bot", api_id=12345, api_hash="...", plugins=dict(root="plugins"))

        # or by hand
        count = app.load_plugins(dict(root="plugins", exclude=["echo"]))
        ```
    """
    config = config or self.plugins
    if not config:
        return 0

    root = config["root"]
    exclude = set(config.get("exclude") or [])
    package = importlib.import_module(root)

    modules = []
    for mod_info in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        leaf = mod_info.name.rsplit(".", 1)[-1]
        if mod_info.name in exclude or leaf in exclude:
            continue
        modules.append(importlib.import_module(mod_info.name))

    registered = 0
    for module in modules:
        for attr in vars(module).values():
            handlers = getattr(attr, "handlers", None)
            if not callable(attr) or not handlers:
                continue
            for handler_cls, func, flt, group in handlers:
                handler = (
                    handler_cls(func)
                    if handler_cls is DisconnectHandler
                    else handler_cls(func, flt)
                )
                self.add_handler(handler, group)
                registered += 1
    return registered
