"""`Client.restart` — stop the client and start it again."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def restart(self: Client, block: bool = True) -> Client:
    """Stop the client and start it again.

    This is :meth:`Client.stop` followed by :meth:`Client.start`.

    Args:
        block: Wait until the client has restarted. Turn it off to restart from
            inside a handler (a blocking stop waits for the running handlers,
            including that one): the restart then runs in the background and
            this returns at once.

    Returns:
        The client itself.

    Raises:
        ConnectionError: When the client isn't started (raised here only when
            ``block`` is on).

    Example:
        ```python
        await app.restart()

        # From inside a handler
        @app.on_message(filters.command("restart") & filters.me)
        async def restart(client, message):
            await client.restart(block=False)
        ```
    """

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
