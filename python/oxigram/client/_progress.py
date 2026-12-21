"""Upload progress: the bridge between the native upload, which reports
from its own thread, and the user's ``progress`` callback. As in Pyrogram,
a coroutine function runs on the client's event loop and a plain function
in the client's executor (so it may block, or call client methods
synchronously)."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from concurrent.futures import Executor
from functools import partial
from typing import Any

from ..errors import StopTransmission


class UploadProgress:
    """Called by the native upload as ``reporter(read, total)`` once per
    part; runs ``progress(read, total, *progress_args)`` from ``loop``
    (a plain function in ``executor``, one call at a time and in order) and
    answers whether the upload should stop (the callback raised
    `StopTransmission`, which ``client.stop_transmission()`` does)."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        progress: Callable[..., Any],
        progress_args: tuple = (),
        executor: Executor | None = None,
    ) -> None:
        self._loop = loop
        self._progress = progress
        self._args = progress_args
        self._executor = executor
        self._is_async = inspect.iscoroutinefunction(progress)
        self._pending: set[asyncio.Task[Any]] = set()
        # created on the loop, on first use
        self._in_order: asyncio.Lock | None = None
        self.stopped = False

    def __call__(self, current: int, total: int) -> bool:
        if not self.stopped:
            self._loop.call_soon_threadsafe(self._run, current, total)
        return self.stopped

    def _run(self, current: int, total: int) -> None:
        if self.stopped:
            return
        if not self._is_async:
            self._track(self._run_in_executor(current, total))
            return
        try:
            outcome = self._progress(current, total, *self._args)
        except StopTransmission:
            self.stopped = True
            return
        if inspect.isawaitable(outcome):
            self._track(self._await(outcome))

    def _track(self, coroutine: Any) -> None:
        task = asyncio.ensure_future(coroutine)
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    async def _run_in_executor(self, current: int, total: int) -> None:
        if self._in_order is None:
            self._in_order = asyncio.Lock()
        async with self._in_order:
            if self.stopped:
                return
            call = partial(self._progress, current, total, *self._args)
            await self._await(self._in_executor(call))

    async def _in_executor(self, call: Callable[[], Any]) -> None:
        outcome = await self._loop.run_in_executor(self._executor, call)
        if inspect.isawaitable(outcome):
            await outcome

    async def _await(self, outcome: Any) -> None:
        try:
            await outcome
        except StopTransmission:
            self.stopped = True

    async def drain(self) -> None:
        """Let the callbacks the upload already reported finish."""
        await asyncio.sleep(0)
        if self._pending:
            await asyncio.gather(*self._pending, return_exceptions=True)
