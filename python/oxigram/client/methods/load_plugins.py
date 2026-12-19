"""`Client.load_plugins` — import plugin modules and register their handlers."""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

from ...handlers import DisconnectHandler

if TYPE_CHECKING:
    from .. import Client


def load_plugins(self: Client, config: dict | None = None) -> int:
    """Import plugin modules and register their handlers.

    Mirrors Pyrogram: modules under ``config["root"]`` are imported
    (skipping ``config["exclude"]``) and every function carrying a
    ``handlers`` list (attached by the class-level ``@Client.on_*``
    decorators) gets registered.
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
