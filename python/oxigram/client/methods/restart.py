"""`Client.restart` — stop the client and start it again."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def restart(self: Client, block: bool = True) -> Client:
    """Stop the client and start it again (with ``block=False``, in the
    background)."""

    async def cycle() -> None:
        await self.stop()
        await self.start()

    if block:
        await cycle()
    else:
        task = self._require_loop().create_task(cycle())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
    return self
