"""Upload progress: the bridge between the native upload, which reports
from its own thread, and the user's ``progress`` callback, which runs on the
client's event loop."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from typing import Any

from ..errors import StopTransmission


class UploadProgress:
    """Called by the native upload as ``reporter(read, total)`` once per
    part; runs ``progress(read, total, *progress_args)`` on ``loop`` and
    answers whether the upload should stop (the callback raised
    `StopTransmission`, which ``client.stop_transmission()`` does)."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        progress: Callable[..., Any],
        progress_args: tuple = (),
    ) -> None:
        self._loop = loop
        self._progress = progress
        self._args = progress_args
        self._pending: set[asyncio.Task[Any]] = set()
        self.stopped = False

    def __call__(self, current: int, total: int) -> bool:
        if not self.stopped:
            self._loop.call_soon_threadsafe(self._run, current, total)
        return self.stopped

    def _run(self, current: int, total: int) -> None:
        if self.stopped:
            return
        try:
            outcome = self._progress(current, total, *self._args)
        except StopTransmission:
            self.stopped = True
            return
        if inspect.isawaitable(outcome):
            task = asyncio.ensure_future(self._await(outcome))
            self._pending.add(task)
            task.add_done_callback(self._pending.discard)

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
