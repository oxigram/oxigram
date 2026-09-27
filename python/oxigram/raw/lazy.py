"""Installable lazy raw packages.

The TL classes are built on demand from the bundled schema, but the *modules*
(``raw.types``, ``raw.functions``, ``raw.functions.messages``, …) are real
entries in ``sys.modules`` the moment the package is imported — so both
``from pyrogram.raw import functions`` and the dotted
``from pyrogram.raw.functions.messages import SendMessage`` resolve, for
every import shim that asks for its own prefix.
"""

from __future__ import annotations

import sys
import types as _types
from typing import Any

from .core import _index, classes_for, layer

_INSTALLED: set[str] = set()


def _namespace_module(name: str, namespace: list[str], category: str) -> _types.ModuleType:
    module = _types.ModuleType(name, f"The {name} namespace of the bundled TL schema.")

    def __getattr__(attribute: str) -> Any:
        classes = classes_for(namespace, category)
        if attribute in classes:
            return classes[attribute]
        # a sub-namespace (functions.messages, …)
        sub = [*namespace, attribute.lower()]
        if any(c["ns"] == sub for c in _index()["by_full"].values() if c["cat"] == category):
            return _namespace_module(f"{name}.{attribute}", sub, category)
        raise AttributeError(f"module {name!r} has no attribute {attribute!r}")

    module.__getattr__ = __getattr__  # type: ignore[method-assign]
    return module


def _all_module(name: str) -> _types.ModuleType:
    module = _types.ModuleType(name, "The whole bundled TL schema.")
    # `all.layer` is the int, like pyrogram.raw.all.layer
    module.__dict__["layer"] = layer()

    def __getattr__(attribute: str) -> Any:
        for category in ("types", "functions"):
            classes = classes_for([], category)
            if attribute in classes:
                return classes[attribute]
        raise AttributeError(f"module {name!r} has no attribute {attribute!r}")

    module.__getattr__ = __getattr__  # type: ignore[method-assign]
    return module


def install(prefix: str) -> None:
    """Register ``{prefix}.types`` / ``{prefix}.functions`` (+ every function
    sub-namespace and ``.all``) under ``sys.modules``. Idempotent per prefix;
    the root package itself must already be imported."""
    if prefix in _INSTALLED or prefix not in sys.modules:
        return
    _INSTALLED.add(prefix)
    root = sys.modules[prefix]

    namespaces = sorted(
        {
            tuple(constructor["ns"])
            for constructor in _index()["by_full"].values()
            if constructor["cat"] == "functions" and constructor["ns"]
        }
    )

    types_module = _namespace_module(f"{prefix}.types", [], "types")
    functions_module = _namespace_module(f"{prefix}.functions", [], "functions")
    root.types = types_module  # type: ignore[attr-defined]
    root.functions = functions_module  # type: ignore[attr-defined]
    root.all = _all_module(f"{prefix}.all")  # type: ignore[attr-defined]
    sys.modules[f"{prefix}.types"] = types_module
    sys.modules[f"{prefix}.functions"] = functions_module
    sys.modules[f"{prefix}.all"] = root.all

    for namespace in namespaces:
        name = f"{prefix}.functions.{'.'.join(namespace)}"
        module = _namespace_module(name, list(namespace), "functions")
        sys.modules[name] = module
        parent = functions_module
        for part in namespace[:-1]:
            parent = getattr(parent, part)
        setattr(parent, namespace[-1], module)
