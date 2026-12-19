"""The hybrid ``on_*`` decorators (see `Client.on_message`).

``@app.on_message(...)`` registers the handler on that client at once;
``@Client.on_message(...)`` (the plugin style) stashes it on the decorated
function, where :meth:`Client.load_plugins` finds it. Both go through
``__get__``, which exposes the same ``(filters, group)`` call for instance
and class access, so type checkers see one clean signature.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Protocol

from ..handlers import DisconnectHandler, Handler, RawUpdateHandler

if TYPE_CHECKING:
    from . import Client


class _DecoratorFactory(Protocol):
    """What ``@app.on_message(...)`` / ``@Client.on_message(...)`` look like."""

    def __call__(
        self, filters: Any | None = None, group: int = 0
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...


class _RawDecoratorFactory(Protocol):
    """What ``@app.on_raw_update(...)`` looks like: raw updates take no filters."""

    def __call__(self, group: int = 0) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...


def _register(obj: Client | None, handler: tuple) -> None:
    """Add ``(handler_cls, func, filters, group)`` to the client, or stash it
    on the function for :meth:`Client.load_plugins` when used on the class."""
    handler_cls, func, filters, group = handler
    if obj is not None:
        obj.add_handler(handler_cls(func, filters), group)
    else:
        if not hasattr(func, "handlers"):
            func.handlers = []
        func.handlers.append(handler)


class _HybridDecorator:
    """An ``on_*`` decorator taking ``(filters, group)``."""

    def __init__(self, handler_cls: type[Handler]) -> None:
        self._handler_cls = handler_cls

    def __get__(
        self,
        obj: Client | None,
        objtype: type[Client] | None = None,
    ) -> _DecoratorFactory:
        handler_cls = self._handler_cls

        def decorator_factory(filters: Any | None = None, group: int = 0):
            def decorator(func):
                _register(obj, (handler_cls, func, filters, group))
                return func

            return decorator

        return decorator_factory


class _RawHybridDecorator:
    """``on_raw_update``: takes ``(group)`` only, raw updates have no filters."""

    def __get__(
        self,
        obj: Client | None,
        objtype: type[Client] | None = None,
    ) -> _RawDecoratorFactory:
        def decorator_factory(group: int = 0):
            def decorator(func):
                _register(obj, (RawUpdateHandler, func, None, group))
                return func

            return decorator

        return decorator_factory


class _DisconnectDecoratorFactory(Protocol):
    """What ``@app.on_disconnect()`` looks like: it takes no arguments."""

    def __call__(self) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...


class _DisconnectHybridDecorator:
    """``on_disconnect``: registers the client's disconnect callback."""

    def __get__(
        self,
        obj: Client | None,
        objtype: type[Client] | None = None,
    ) -> _DisconnectDecoratorFactory:
        def decorator_factory():
            def decorator(func):
                if obj is not None:
                    obj.add_handler(DisconnectHandler(func))
                else:
                    _register(None, (DisconnectHandler, func, None, 0))
                return func

            return decorator

        return decorator_factory
