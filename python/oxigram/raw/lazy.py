"""Installable lazy raw packages.

The TL classes are built on demand from the bundled schema, but the modules
(``raw.types``, ``raw.functions``, ``raw.types.messages``, ...) are real
``sys.modules`` entries from the moment the package is imported, so dotted
imports such as ``from pyrogram.raw.functions.messages import SendMessage``
resolve under every prefix that installs them.
"""

from __future__ import annotations

import sys
import types as _types
from typing import Any

from .core import class_names, find_class, layer, namespaces

_INSTALLED: set[str] = set()


def _namespace_module(name: str, category: str, namespace: tuple[str, ...]) -> _types.ModuleType:
    module = _types.ModuleType(name, f"The {name} namespace of the bundled TL schema.")

    def __getattr__(attribute: str) -> Any:
        cls = find_class(category, namespace, attribute)
        if cls is None:
            raise AttributeError(f"module {name!r} has no attribute {attribute!r}")
        # Later lookups bypass __getattr__.
        setattr(module, attribute, cls)
        return cls

    def __dir__() -> list[str]:
        return sorted({*module.__dict__, *class_names(category, namespace)})

    module.__getattr__ = __getattr__  # type: ignore[method-assign]
    module.__dir__ = __dir__  # type: ignore[method-assign]
    return module


def _all_module(name: str) -> _types.ModuleType:
    module = _types.ModuleType(name, "The whole bundled TL schema.")
    module.__dict__["layer"] = layer()

    def __getattr__(attribute: str) -> Any:
        for category in ("types", "functions"):
            cls = find_class(category, (), attribute)
            if cls is not None:
                return cls
        raise AttributeError(f"module {name!r} has no attribute {attribute!r}")

    module.__getattr__ = __getattr__  # type: ignore[method-assign]
    return module


def _install_category(root: _types.ModuleType, prefix: str, category: str) -> None:
    top = _namespace_module(f"{prefix}.{category}", category, ())
    sys.modules[top.__name__] = top
    setattr(root, category, top)

    # sorted, so a parent namespace is registered before its children
    for namespace in namespaces(category):
        name = ".".join([top.__name__, *namespace])
        module = _namespace_module(name, category, namespace)
        sys.modules[name] = module
        parent = sys.modules[".".join([top.__name__, *namespace[:-1]])]
        setattr(parent, namespace[-1], module)


def install(prefix: str) -> None:
    """Register ``{prefix}.types``, ``{prefix}.functions`` (with every
    sub-namespace of both) and ``{prefix}.all`` in ``sys.modules``.

    Idempotent per prefix; the root package must already be imported.
    """
    if prefix in _INSTALLED or prefix not in sys.modules:
        return
    _INSTALLED.add(prefix)
    root = sys.modules[prefix]

    for category in ("types", "functions"):
        _install_category(root, prefix, category)

    all_module = _all_module(f"{prefix}.all")
    sys.modules[all_module.__name__] = all_module
    root.all = all_module  # type: ignore[attr-defined]
