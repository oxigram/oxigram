"""`Client.load_plugins` — import plugin modules and register their handlers."""

from __future__ import annotations

import importlib
import logging
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING, Any

from ...handlers import DisconnectHandler

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


def load_plugins(self: Client, config: dict | None = None) -> int:
    """Import plugin modules and register the handlers they define.

    Every ``.py`` module under the ``root`` package is imported, recursively
    (subfolders need no ``__init__.py``) and in path order, and each function
    decorated with a class-level decorator such as ``@Client.on_message(...)``
    (rather than ``@app.on_message(...)``) is registered on this client, in
    the group the decorator named. :meth:`Client.initialize` calls this for
    the ``plugins`` the client was created with, so you rarely need to call
    it yourself.

    ``include`` and ``exclude`` entries are module paths relative to
    ``root`` (``"admin.ban"`` for ``plugins/admin/ban.py``), optionally
    followed by function names to pick from it: ``"admin.ban ban unban"``.
    With ``include``, only the listed modules (or functions) load, in that
    order; ``exclude`` then drops modules or functions. Modules and functions
    that don't exist are skipped with a warning.

    Args:
        config: Which plugins to load: a dict with ``"root"``, the importable
            name of the package holding them (such as ``"plugins"``), and
            optionally ``"include"`` and ``"exclude"``, lists of entries as
            above (``exclude`` also takes a module's full dotted name or its
            last name part), and ``"enabled"``, ``False`` to load nothing.
            Defaults to the client's ``plugins``.

    Returns:
        How many handlers were registered; ``0`` when there is no plugin
        configuration or it is disabled.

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

        # only some modules, one of them partly
        app.load_plugins(dict(root="plugins", include=["admin.ban ban unban", "echo"]))
        ```
    """
    return len(_load(self, config or self.plugins))


def _entries(items: list[str] | None) -> list[tuple[str, list[str] | None]]:
    """``"module fn1 fn2"`` entries as ``(module, [fn1, fn2])``; a bare
    module is ``(module, None)``: all of its handlers."""
    entries = []
    for item in items or []:
        module, *functions = item.split()
        entries.append((module, functions or None))
    return entries


def _walk(root: str) -> list[str]:
    """The dotted names of every ``.py`` module under the ``root`` package,
    recursively, subfolders without ``__init__.py`` included, sorted by path."""
    package = importlib.import_module(root)
    found: dict[tuple[str, ...], str] = {}
    for directory in getattr(package, "__path__", []):
        for path in Path(directory).rglob("*.py"):
            parts = path.relative_to(directory).with_suffix("").parts
            # a package's own module is the package
            name_parts = parts[:-1] if parts[-1] == "__init__" else parts
            found.setdefault(parts, ".".join((root, *name_parts)))
    return [found[parts] for parts in sorted(found)]


def _handlers_of(module: ModuleType, names: list[str] | None) -> list[tuple[str, tuple]]:
    """``(function name, decorator entry)`` for the handlers the module's
    functions carry; with ``names``, only those functions' (a missing one is
    logged)."""
    found = []
    for name in names if names is not None else list(vars(module)):
        attr = getattr(module, name, None)
        handlers = getattr(attr, "handlers", None)
        if not callable(attr) or not isinstance(handlers, list):
            if names is not None:
                log.warning('Ignoring non-existent function "%s" from "%s"', name, module.__name__)
            continue
        found += [(name, entry) for entry in handlers]
    return found


def _import(module_name: str) -> ModuleType | None:
    """The module, or ``None`` (logged) when it is missing or a package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        log.warning('Ignoring non-existent module "%s"', module_name)
        return None
    if hasattr(module, "__path__"):
        log.warning('Ignoring namespace "%s"', module_name)
        return None
    return module


def _load(self: Client, config: dict | None) -> list[tuple[Any, int]]:
    """Register the plugins ``config`` names; the ``(handler, group)`` pairs
    that were added."""
    if not config or not config.get("enabled", True):
        return []

    root = config["root"]
    include = _entries(config.get("include"))
    exclude = _entries(config.get("exclude"))

    if include:
        selected = [
            (module, names)
            for path, names in include
            if (module := _import(f"{root}.{path}")) is not None
        ]
    else:
        selected = [(importlib.import_module(name), None) for name in _walk(root)]

    def excluded(module: ModuleType, function: str) -> bool:
        for path, names in exclude:
            matches = module.__name__ == f"{root}.{path}"
            # oxigram also takes full dotted names and a module's last name
            if not matches and not self._legacy:
                matches = path in (module.__name__, module.__name__.rsplit(".", 1)[-1])
            if matches and (names is None or function in names):
                return True
        return False

    added: list[tuple[Any, int]] = []
    for module, names in selected:
        for function, (handler_cls, func, flt, group) in _handlers_of(module, names):
            if excluded(module, function):
                continue
            handler = (
                handler_cls(func) if handler_cls is DisconnectHandler else handler_cls(func, flt)
            )
            self.add_handler(handler, group)
            added.append((handler, group))
            log.info(
                '[%s] [LOAD] %s("%s") in group %d from "%s"',
                self.name,
                type(handler).__name__,
                function,
                group,
                module.__name__,
            )
    if added:
        log.info('[%s] Loaded %d plugin handlers from "%s"', self.name, len(added), root)
    else:
        log.warning('[%s] No plugin loaded from "%s"', self.name, root)
    return added
