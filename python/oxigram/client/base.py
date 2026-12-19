"""The shared core of `Client`.

`ClientBase` owns the state every method builds on — the constructor,
the native-call bridge, parse-mode helpers and chat-id resolution — plus
the small infrastructure surface (`set_parse_mode`, handler registry,
`id`/`username`). The API methods themselves live one-per-file in
`methods/` and are assembled onto `Client` by `client/__init__.py`.
"""

from __future__ import annotations

import asyncio
import contextlib
import getpass
import inspect
import json
import logging
import os
import re
import signal
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, cast

from .. import errors
from ..dispatcher import Dispatcher
from ..enums import ParseMode
from ..parser import Parser
from ..types import (
    ForceReply,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    User,
)
from ..types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from .._oxigram import PyClient as _PyClient

    # `ClientBase` is only ever mixed into `Client` (see `client/__init__.py`);
    # `self` in its methods *is* the assembled class at runtime.
    from . import Client

log = logging.getLogger(__name__)


WORKERS: int = min(32, (os.cpu_count() or 1) + 4)

# Pyrogram's constructor kwargs; ones with no native effect yet are accepted
# and ignored with a warning so existing bots keep running.
_KNOWN_KWARGS = {
    "app_version",
    "device_model",
    "system_version",
    "lang_code",
    "ipv6",
    "proxy",
    "test_mode",
    "bot_token",
    "session_string",
    "in_memory",
    "phone_number",
    "phone_code",
    "password",
    "workers",
    "workdir",
    "plugins",
    "parse_mode",
    "no_updates",
    "takeout",
    "sleep_threshold",
    "hide_password",
    "max_concurrent_transmissions",
}
_IGNORED_KWARGS = _KNOWN_KWARGS - {
    "bot_token",
    "phone_number",
    "phone_code",
    "password",
    "hide_password",
    "workers",
    "workdir",
    "parse_mode",
    "no_updates",
    "plugins",
}


class Cache:
    """A bounded cache with FIFO eviction — Pyrogram's `client.message_cache`
    shape: insertion-ordered, evicts the oldest half once full."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.store: dict[tuple[int, int], Any] = {}

    def __getitem__(self, key: tuple[int, int]) -> Any:
        return self.store.get(key, None)

    def __setitem__(self, key: tuple[int, int], value: Any) -> None:
        if key in self.store:
            del self.store[key]
        self.store[key] = value
        if len(self.store) > self.capacity:
            for _ in range(self.capacity // 2 + 1):
                del self.store[next(iter(self.store))]


class ClientBase:
    """The state and plumbing shared by every `Client` method."""

    def __init__(
        self,
        name: str | None = None,
        api_id: int | None = None,
        api_hash: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.name: str = name if name is not None else "oxigram"
        self.api_id: int | None = int(api_id) if api_id else None
        self.api_hash: str | None = api_hash

        for key in kwargs:
            if key not in _KNOWN_KWARGS:
                raise TypeError(f"Client() got an unexpected keyword argument {key!r}")
        for key in kwargs:
            if key in _IGNORED_KWARGS:
                log.warning("Client argument %r is accepted but has no effect in oxigram yet", key)

        self.bot_token: str | None = kwargs.get("bot_token")
        self.phone_number: str | None = kwargs.get("phone_number")
        self.phone_code: str | None = kwargs.get("phone_code")
        self.password: str | None = kwargs.get("password")
        self.hide_password: bool = bool(kwargs.get("hide_password"))
        self.workers: int = kwargs.get("workers") or WORKERS
        self.workdir: Path = Path(kwargs.get("workdir") or ".")
        self.parse_mode: Any = kwargs.get("parse_mode") or ParseMode.DEFAULT
        self.no_updates: bool = bool(kwargs.get("no_updates"))
        self.plugins: dict | None = kwargs.get("plugins")

        self.executor: ThreadPoolExecutor = ThreadPoolExecutor(
            self.workers, thread_name_prefix="Handler"
        )
        self.dispatcher = Dispatcher(cast("Client", self))

        self.loop: asyncio.AbstractEventLoop | None = None
        self.me: User | None = None
        # Parsed messages by (chat id, message id) — the reply resolution
        # (`Message._parse`) reads it before fetching over the wire, like
        # Pyrogram's `client.message_cache`.
        self.message_cache: Cache = Cache(10000)
        # strong references to fire-and-forget tasks (block=False calls)
        self._background_tasks: set[asyncio.Task] = set()
        self._native: Any = None
        self._client: _PyClient | None = None

    # -- lifecycle state --------------------------------------------------------

    @property
    def is_started(self) -> bool:
        return self._client is not None

    def _require_client(self) -> _PyClient:
        if self._client is None:
            raise ConnectionError(
                "client is not started; use `async with` or `await client.start()` first"
            )
        return self._client

    def _require_loop(self) -> asyncio.AbstractEventLoop:
        if self.loop is None:
            raise ConnectionError("client is not started")
        return self.loop

    # -- parse mode --------------------------------------------------------------

    def set_parse_mode(self, parse_mode: Any) -> None:
        self.parse_mode = parse_mode

    def _parse_mode_enum(self, parse_mode: Any) -> Any:
        """The parse mode as our `ParseMode` for the dialect parser."""
        mode = parse_mode or self.parse_mode
        value = mode.value if hasattr(mode, "value") else mode
        if value in ("html", ParseMode.HTML.value):
            return ParseMode.HTML
        if value in ("disabled", "none", ParseMode.DISABLED.value):
            return ParseMode.DISABLED
        if value in ("markdown", ParseMode.MARKDOWN.value):
            return ParseMode.MARKDOWN
        if value in ("default", "", ParseMode.DEFAULT.value) or value is None:
            return ParseMode.DEFAULT
        raise ValueError(f"Invalid parse mode {mode!r}")

    async def _parse_text_entities(
        self, text: str, parse_mode: Any, entities: Any
    ) -> tuple[str, str | None]:
        """Pyrogram's `parse_text_entities` contract: an `entities` list
        overrides the parse mode (text verbatim); otherwise the parse-mode
        parser runs here. Returns the text and its entity list as JSON, or
        ``None`` for plain text: the core sends the text verbatim either way.
        """
        if entities:
            serialized = [
                entity._to_native_dict() if hasattr(entity, "_to_native_dict") else dict(entity)
                for entity in entities
            ]
            return str(text), json.dumps(serialized)
        parsed = await Parser(cast("Client", self)).parse(text, self._parse_mode_enum(parse_mode))
        if parsed["entities"]:
            return parsed["message"], json.dumps(parsed["entities"])
        return parsed["message"], None

    async def _reply_markup_json(self, reply_markup: ReplyMarkup | None) -> str | None:
        """The markup as the core's JSON; ``user_id`` buttons get the user's
        access hash, which the core needs and cannot look up itself."""
        if reply_markup is None:
            return None
        if not isinstance(
            reply_markup,
            (InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply),
        ):
            raise TypeError(f"unsupported reply_markup {reply_markup!r}")
        native = reply_markup._to_native()
        for row in native.get("rows", []) if native["type"] == "inline" else []:
            for button in row:
                if "user_id" in button:
                    peer = await cast("Client", self).resolve_peer(button["user_id"])
                    button["access_hash"] = getattr(peer, "access_hash", 0)
        return json.dumps(native)

    async def _resolve_chat_id(self, chat_id: int | str) -> int:
        """A chat argument as its marked id. Strings are cleaned like
        Pyrogram's ``resolve_peer``: ``"me"``/``"self"`` is the account, a
        number left over is a phone number (which oxigram cannot look up,
        so ``PeerIdInvalid`` like an unknown one in Pyrogram), anything else
        a username."""
        if not isinstance(chat_id, str):
            return int(chat_id)
        if chat_id in ("me", "self"):
            if self.me is None or self.me.id is None:
                raise ValueError("'me' cannot be used before the client is started")
            return int(self.me.id)
        username = re.sub(r"[@+\s]", "", chat_id.lower())
        if not username or username.lstrip("-").isdigit():
            raise errors.PeerIdInvalid()
        chat = await self._call(self._require_client().resolve_username, username)
        if chat is None:
            raise errors.UsernameNotOccupied()
        return json.loads(chat)["id"]

    # -- native bridge ------------------------------------------------------------

    async def _call(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        """Call a native method, bridging both bridge generations.

        The coroutine bridge returns pyo3 awaitables (driven by the tokio
        runtime — zero threads per call); the few genuinely blocking calls
        (the constructor, and anything a test mocks in) still run through
        the executor. Awaiting an awaitable and awaiting an executor future
        are the same from the caller's side.
        """
        try:
            result = fn(*args, **kwargs)
        except Exception as e:
            if self._native is not None and isinstance(e, self._native.OxigramError):
                raise errors.from_native(str(e)) from e
            raise
        if not inspect.isawaitable(result):
            return result
        try:
            return await result
        except Exception as e:
            if self._native is not None and isinstance(e, self._native.OxigramError):
                raise errors.from_native(str(e)) from e
            raise

    async def _fetch_update(self) -> dict | None:
        """The next update envelope.

        The direct-dict hot path hands the schema v1 envelope over as a
        dict (the same schema the JSON strings carried, without the
        serialize/parse round trip); a JSON string (older cores, tests) is
        decoded the same way.
        """
        raw = await self._call(self._require_client().next_update)
        if raw is None:
            return None
        if isinstance(raw, dict):
            return raw
        return json.loads(raw)

    # -- handler registry -----------------------------------------------------------

    def add_handler(self, handler: Any, group: int = 0) -> Any:
        self.dispatcher.add_handler(handler, group)
        return handler

    def remove_handler(self, handler: Any, group: int = 0) -> None:
        self.dispatcher.remove_handler(handler, group)

    # -- misc -------------------------------------------------------------------------

    @property
    def id(self) -> int | None:
        return self.me.id if self.me else None

    @property
    def username(self) -> str | None:
        return self.me.username if self.me else None


def random_id() -> int:
    """A random 63-bit integer, Pyrogram's ``rnd_id`` shape (message
    random ids, download file names)."""
    import struct

    return struct.unpack("<q", os.urandom(8))[0]


async def ainput(prompt: str = "", *, hide: bool = False) -> str:
    """``input`` that does not block the event loop (getpass when hidden)."""
    with ThreadPoolExecutor(1) as executor:
        call = partial(getpass.getpass if hide else input, prompt)
        return await asyncio.get_event_loop().run_in_executor(executor, call)


async def idle() -> None:
    """Block until SIGINT/SIGTERM/SIGABRT is received (like pyrogram.idle)."""
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handler() -> None:
        stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGABRT):
        with contextlib.suppress(NotImplementedError, ValueError, OSError):
            loop.add_signal_handler(sig, handler)

    await stop.wait()
