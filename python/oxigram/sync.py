"""Synchronous use, as Pyrogram allows it.

Importing oxigram makes every coroutine method of the client and of the
types (and :func:`idle` and :func:`compose`) usable without ``await``:

* inside a running event loop, a call returns its coroutine, as usual, to
  be awaited;
* in a thread of its own while the client's loop runs elsewhere (a plain
  ``def`` handler, which the dispatcher runs in its executor), the call is
  handed to the client's loop and its result waited for;
* with no loop running at all (a script), the call drives the client's
  loop, or for a client not started yet a shared one, until it is done.

Async generator methods become plain generators the same way. ``with
app:`` starts and stops a client synchronously.
"""

from __future__ import annotations

import asyncio
import functools
import inspect
import warnings
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

# The loop synchronous calls (and Client.run) drive while no client owns one
# yet; a client started synchronously keeps it as its own.
_shared_loop: asyncio.AbstractEventLoop | None = None


def _current_loop() -> asyncio.AbstractEventLoop | None:
    """The thread's current (set, not running) event loop, if it has an
    open one. Before Python 3.14 asking may create and set one, as
    ``asyncio.get_event_loop()`` always did for scripts."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            return None
    return None if loop.is_closed() else loop


def _sync_loop() -> asyncio.AbstractEventLoop:
    """The loop to drive from synchronous code: the thread's current loop
    when there is one (so objects already bound to it, such as a scheduler
    started earlier, run too), else the shared loop, made current when
    nothing else is, as Pyrogram's import does."""
    global _shared_loop
    current = _current_loop()
    if current is not None and not current.is_running():
        _shared_loop = current
    elif _shared_loop is None or _shared_loop.is_closed():
        _shared_loop = asyncio.new_event_loop()
        if current is None:
            asyncio.set_event_loop(_shared_loop)
    return _shared_loop


def _owner_loop(args: tuple[Any, ...]) -> asyncio.AbstractEventLoop | None:
    """The event loop of the client a call belongs to: the client itself
    as ``self``, or the client an object (a Message, a Chat) is bound to."""
    if not args:
        return None
    owner = args[0]
    loop = getattr(owner, "loop", None)
    if not isinstance(loop, asyncio.AbstractEventLoop):
        loop = getattr(getattr(owner, "_client", None), "loop", None)
    if isinstance(loop, asyncio.AbstractEventLoop) and not loop.is_closed():
        return loop
    return None


def _iterate(agen: AsyncIterator[Any], step: Callable[[Any], Any]) -> Iterator[Any]:
    """An async iterator as a plain one, each item fetched by ``step``."""
    while True:
        try:
            yield step(agen.__anext__())
        except StopAsyncIteration:
            return


def resolve(result: Any, args: tuple[Any, ...]) -> Any:
    """Run a coroutine (or iterate an async generator) a method returned,
    according to where it was called from (see the module docstring);
    anything else is already a result."""
    if not (inspect.iscoroutine(result) or inspect.isasyncgen(result)):
        return result
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        return result

    owner = _owner_loop(args)
    if owner is not None and owner.is_running():
        # Another thread: the client's loop does the work.
        def threadsafe(coroutine: Any) -> Any:
            return asyncio.run_coroutine_threadsafe(coroutine, owner).result()

        if inspect.isasyncgen(result):
            return _iterate(result, threadsafe)
        return threadsafe(result)

    loop = owner or _sync_loop()
    if inspect.isasyncgen(result):
        return _iterate(result, loop.run_until_complete)
    return loop.run_until_complete(result)


def async_to_sync(function: Callable[..., Any]) -> Callable[..., Any]:
    """``function`` usable both awaited and synchronously."""

    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return resolve(function(*args, **kwargs), args)

    wrapper.__oxigram_sync__ = True  # type: ignore[attr-defined]
    return wrapper


def wrap(cls: type) -> None:
    """Make the public coroutine and async generator methods ``cls``
    defines usable synchronously. An alias (``reply = reply_text``) stays
    the same object as its original."""
    wrappers: dict[int, Callable[..., Any]] = {}
    for name, member in list(vars(cls).items()):
        if name.startswith("_") or getattr(member, "__oxigram_sync__", False):
            continue
        if inspect.iscoroutinefunction(member) or inspect.isasyncgenfunction(member):
            wrapper = wrappers.setdefault(id(member), async_to_sync(member))
            setattr(cls, name, wrapper)


def wrap_all() -> None:
    """Wrap the client and every type (run once, on import)."""
    from . import types
    from .client import Client
    from .client.base import ClientBase

    classes: tuple[type, ...] = (Client, ClientBase)
    for cls in classes:
        wrap(cls)
    for value in vars(types).values():
        if inspect.isclass(value) and value.__module__.startswith("oxigram.types"):
            for cls in value.__mro__:
                if cls.__module__.startswith("oxigram.types"):
                    wrap(cls)
