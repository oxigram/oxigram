"""Dispatcher with Pyrogram's exact update-propagation semantics (DESIGN.md §4.1)."""

from __future__ import annotations

import asyncio
import inspect
import logging
from typing import TYPE_CHECKING, Any

from .errors import ContinuePropagation, StopPropagation
from .handlers import (
    CallbackQueryHandler,
    EditedMessageHandler,
    Handler,
    InlineQueryHandler,
    MessageHandler,
    RawUpdateHandler,
)
from .types import CallbackQuery, InlineQuery, Message

if TYPE_CHECKING:
    from .client import Client

log = logging.getLogger(__name__)


class Dispatcher:
    def __init__(self, client: Client) -> None:
        self.client = client
        self.updates_queue: asyncio.Queue = asyncio.Queue()
        self.groups: dict[int, list[Handler]] = {}  # group id -> [Handler], sorted by id
        self.worker_tasks: list[asyncio.Task] = []
        self.pump_task: asyncio.Task | None = None

    # -- handler registry -----------------------------------------------------

    def add_handler(self, handler: Any, group: int = 0) -> None:
        if group not in self.groups:
            self.groups[group] = []
            self.groups = dict(sorted(self.groups.items()))
        self.groups[group].append(handler)

    def remove_handler(self, handler: Any, group: int = 0) -> None:
        if group not in self.groups:
            raise ValueError(f"Group {group} does not exist. Handler was not removed.")
        self.groups[group].remove(handler)

    # -- lifecycle -------------------------------------------------------------

    async def start(self) -> None:
        if self.client.no_updates:
            return
        self.worker_tasks = [
            asyncio.create_task(self._worker(), name=f"OxigramHandler{i}")
            for i in range(self.client.workers)
        ]
        self.pump_task = asyncio.create_task(self._pump())

    async def stop(self) -> None:
        """Stop workers. The client must have requested native stop first, so
        the pump exits on its own (next_update returns None)."""
        if self.pump_task is not None:
            await asyncio.gather(self.pump_task, return_exceptions=True)
            self.pump_task = None

        if self.worker_tasks:
            for _ in self.worker_tasks:
                self.updates_queue.put_nowait(None)
            await asyncio.gather(*self.worker_tasks, return_exceptions=True)
            self.worker_tasks.clear()

    # -- update pump ------------------------------------------------------------

    async def _pump(self) -> None:
        """Pull update envelopes from the native core into the queue.

        Exits when the native stream is stopped (`next_update` returns
        `None`), after the queue has been fully processed.
        """
        while True:
            raw = await self.client._fetch_update()
            if raw is None:
                break
            await self.updates_queue.put(raw)

        await self.updates_queue.join()

    # -- workers ---------------------------------------------------------------

    async def _worker(self) -> None:
        while True:
            packet = await self.updates_queue.get()
            try:
                if packet is None:
                    return
                await self._process(packet)
            except StopPropagation:
                pass
            except Exception as e:
                log.exception(e)
            finally:
                self.updates_queue.task_done()

    async def _process(self, raw: dict) -> None:
        client = self.client

        parsed_update, handler_type = await self._parse(client, raw)

        for group in self.groups.values():
            for handler in group:
                args: tuple[Any, ...] | None = None

                if handler_type is not None and isinstance(handler, handler_type):
                    try:
                        if await handler.check(client, parsed_update):
                            args = (parsed_update,)
                    except Exception as e:
                        log.exception(e)
                        continue

                elif isinstance(handler, RawUpdateHandler):
                    args = (raw, None, None)

                if args is None:
                    continue

                try:
                    if inspect.iscoroutinefunction(handler.callback):
                        await handler.callback(client, *args)
                    else:
                        await client._require_loop().run_in_executor(
                            client.executor, handler.callback, client, *args
                        )
                except StopPropagation:
                    return
                except ContinuePropagation:
                    continue
                except Exception as e:
                    log.exception(e)

                break

    @staticmethod
    async def _parse(client: Client, raw: dict) -> tuple[Any, type | None]:
        """(parsed update, handler class) or (None, None) for unhandled types.

        Messages go through `Message._parse` — Pyrogram's `replies=1`
        update path — so reply headers resolve to `reply_to_message` (the
        client's message cache first, the wire on a miss)."""
        update_type = raw.get("type")
        if update_type == "new_message":
            return await Message._parse(client, raw["message"]), MessageHandler
        if update_type == "edited_message":
            return await Message._parse(client, raw["message"]), EditedMessageHandler
        if update_type == "callback_query":
            return CallbackQuery._from_dict(client, raw["callback_query"]), CallbackQueryHandler
        if update_type == "inline_query":
            return InlineQuery._from_dict(client, raw["inline_query"]), InlineQueryHandler
        return None, None
