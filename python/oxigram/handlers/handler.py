import inspect


class Handler:
    def __init__(self, callback, filters=None):
        self.callback = callback
        self.filters = filters

    async def check(self, client, update):
        if callable(self.filters):
            if inspect.iscoroutinefunction(self.filters.__call__):
                return await self.filters(client, update)
            return await client.loop.run_in_executor(
                client.executor, self.filters, client, update
            )

        return True
