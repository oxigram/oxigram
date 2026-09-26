from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any, Callable, Optional

if TYPE_CHECKING:
    from ..client import Client


class Handler:
    def __init__(self, callback: Callable, filters: Optional[Any] = None) -> None:
        self.callback = callback
        self.filters = filters

    async def check(self, client: Client, update: Any) -> bool:
        check: Any = self.filters
        if check is None or not callable(check):
            return True

        # re-alias as Any so the callable() narrowing doesn't erase awaitability
        call: Any = check
        if inspect.iscoroutinefunction(call.__call__):
            return bool(await call(client, update))

        return bool(
            await client._require_loop().run_in_executor(
                client.executor, call, client, update
            )
        )
