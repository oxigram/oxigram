"""The hybrid ``on_*`` decorators (see `Client.on_message`).

``@app.on_message(...)`` registers the handler on that client at once;
``@Client.on_message(...)`` (the plugin style) stashes it on the decorated
function, where :meth:`Client.load_plugins` finds it. Both go through
``__get__``, which exposes the same ``(filters, group)`` call for instance
and class access, so type checkers see one clean signature.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Protocol

from ..handlers import Handler

if TYPE_CHECKING:
    from . import Client


class _DecoratorFactory(Protocol):
    """What ``@app.on_message(...)`` / ``@Client.on_message(...)`` look like."""

    def __call__(
        self, filters: Any | None = None, group: int = 0
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...


class _HybridDecorator:
    """The dual-natured ``on_*`` decorators (see ``Client.on_message``).

    ``@app.on_message(...)`` registers the handler on that client at once;
    ``@Client.on_message(...)`` (the plugin style) stashes it on the decorated
    function, where :meth:`Client.load_plugins` finds it. Both go through
    ``__get__``, which exposes the same ``(filters, group)`` call for instance
    and class access, so type checkers see one clean signature.
    """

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
                if obj is not None:
                    obj.add_handler(handler_cls(func, filters), group)
                else:
                    if not hasattr(func, "handlers"):
                        func.handlers = []  # type: ignore[attr-defined]
                    func.handlers.append(  # type: ignore[attr-defined]
                        (handler_cls, func, filters, group)
                    )
                return func

            return decorator

        return decorator_factory
