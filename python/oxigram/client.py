"""The Pyrogram-compatible high-level client (DESIGN.md §4.4)."""

import asyncio
import contextlib
import json
import logging
import os
import signal
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

from . import bridge, enums, errors
from .dispatcher import Dispatcher
from .enums import ChatType, ParseMode
from .errors import ContinuePropagation, StopPropagation
from .handlers import MessageHandler
from .types import Chat, Message, User

log = logging.getLogger(__name__)

WORKERS = min(32, (os.cpu_count() or 1) + 4)

# Pyrogram's constructor kwargs; ones with no native effect yet are accepted
# and ignored with a warning so existing bots keep running.
_KNOWN_KWARGS = {
    "app_version", "device_model", "system_version", "lang_code", "ipv6",
    "proxy", "test_mode", "bot_token", "session_string", "in_memory",
    "phone_number", "phone_code", "password", "workers", "workdir", "plugins",
    "parse_mode", "no_updates", "takeout", "sleep_threshold", "hide_password",
    "max_concurrent_transmissions",
}
_IGNORED_KWARGS = _KNOWN_KWARGS - {
    "bot_token", "workers", "workdir", "parse_mode", "no_updates",
}


class Client:
    """A Telegram MTProto client, drop-in compatible with a Pyrogram bot."""

    def __init__(self, name: str = None, api_id: int = None, api_hash: str = None, **kwargs):
        self.name = name if name is not None else "oxigram"
        self.api_id = int(api_id) if api_id else None
        self.api_hash = api_hash

        for key in kwargs:
            if key not in _KNOWN_KWARGS:
                raise TypeError(f"Client() got an unexpected keyword argument {key!r}")
        for key in kwargs:
            if key in _IGNORED_KWARGS:
                log.warning("Client argument %r is accepted but has no effect in oxigram yet", key)

        self.bot_token = kwargs.get("bot_token")
        self.workers = kwargs.get("workers") or WORKERS
        self.workdir = Path(kwargs.get("workdir") or ".")
        self.parse_mode = kwargs.get("parse_mode") or ParseMode.DEFAULT
        self.no_updates = bool(kwargs.get("no_updates"))

        if bridge.is_fake() and not (self.api_id and self.api_hash):
            # Offline scripted mode (OXIGRAM_FAKE_NATIVE, DESIGN.md §8) so that
            # bots written against real credentials run unchanged without them.
            self.api_id = self.api_id or 1
            self.api_hash = self.api_hash or "fake"

        self.executor = ThreadPoolExecutor(self.workers, thread_name_prefix="Handler")
        self.dispatcher = Dispatcher(self)

        self.loop = None
        self.me: User = None
        self._native = None
        self._client = None

    # -- lifecycle --------------------------------------------------------

    @property
    def is_started(self) -> bool:
        return self._client is not None

    async def start(self, bot_token: str = None):
        """Connect, authorize (bot token), and begin pumping updates."""
        if self.is_started:
            raise ConnectionError("Client is already started")

        if not self.api_id or not self.api_hash:
            raise ValueError(
                "api_id and api_hash are required (get yours at https://my.telegram.org)"
            )

        self.loop = asyncio.get_running_loop()
        self._native = bridge.load_native()

        self.workdir.mkdir(parents=True, exist_ok=True)
        session_path = self.workdir / f"{self.name}.oxigram.session"

        try:
            self._client = self._native.PyClient(
                self.api_id, self.api_hash, str(session_path)
            )

            token = bot_token or self.bot_token
            if not token and bridge.is_fake():
                token = "1:fake"
            if not await self._call(self._client.is_authorized):
                if not token:
                    raise errors.OxigramError(
                        "no bot token available; the PoC supports bot accounts only "
                        "(pass bot_token= or the TELEGRAM_BOT_TOKEN environment variable)"
                    )
                me = await self._call(self._client.sign_in_bot, token)
                if me:
                    log.info("Signed in as %s", json.loads(me).get("username"))

            if not self.no_updates:
                await self._call(self._client.start_updates, True)

            self.me = User._from_dict(json.loads(await self._call(self._client.get_me)))
            await self.dispatcher.start()
            log.info("Client started (%s)", self.me.username)
            return self
        except Exception:
            await self._hard_stop()
            raise

    async def stop(self, block: bool = True):
        """Stop the client: cancel update pumping, sync state, disconnect."""
        if not self.is_started:
            raise ConnectionError("Client is already stopped")

        if block:
            await self._do_stop()
        else:
            self.loop.create_task(self._do_stop())

        return self

    async def _do_stop(self):
        if self._client is not None:
            # Native stop first: it cancels next_update() so the pump can exit.
            with contextlib.suppress(Exception):
                await self._call(self._client.stop)
        self._client = None
        await self.dispatcher.stop()
        log.info("Client stopped")

    async def _hard_stop(self):
        """Best-effort stop used when start() fails halfway."""
        if self._client is not None:
            with contextlib.suppress(Exception):
                await self._call(self._client.stop)
        self._client = None
        if self.dispatcher.worker_tasks or self.dispatcher.pump_task:
            with contextlib.suppress(Exception):
                await self.dispatcher.stop()

    async def __aenter__(self):
        return await self.start()

    async def __aexit__(self, *args):
        try:
            await self.stop()
        except ConnectionError:
            pass

    def run(self, coroutine=None):
        """Start the client, idle until a signal, then stop.

        If a coroutine is passed, run it to completion instead (Pyrogram
        semantics). In offline fake mode (OXIGRAM_FAKE_NATIVE), drains the
        scripted updates and exits — see README.
        """
        if coroutine is not None:
            asyncio.run(coroutine)
            return

        if bridge.is_fake():
            asyncio.run(self._run_drained())
        else:
            asyncio.run(self._run_idle())

    async def _run_idle(self):
        if not self.is_started:
            await self.start()
        try:
            await idle()
        finally:
            try:
                await self.stop()
            except ConnectionError:
                pass

    async def _run_drained(self):
        if not self.is_started:
            await self.start()
        try:
            await self.dispatcher.drained.wait()
        finally:
            try:
                await self.stop()
            except ConnectionError:
                pass

    # -- native bridge ------------------------------------------------------

    async def _call(self, fn, *args, **kwargs):
        call = partial(fn, *args, **kwargs)
        try:
            return await self.loop.run_in_executor(self.executor, call)
        except Exception as e:
            if self._native is not None and isinstance(e, self._native.OxigramError):
                raise errors.from_native(str(e)) from e
            raise

    async def _fetch_update(self):
        raw = await self._call(self._client.next_update)
        if raw is None:
            return None
        return json.loads(raw)

    def _assert_started(self):
        if not self.is_started:
            raise ConnectionError(
                "client is not started; use `async with` or `await client.start()` first"
            )

    def _parse_mode_string(self, parse_mode) -> str:
        mode = parse_mode or self.parse_mode
        value = mode.value if hasattr(mode, "value") else mode
        if value in ("html", ParseMode.HTML.value):
            return "html"
        if value in ("disabled", ParseMode.DISABLED.value):
            return "none"
        return "markdown"  # DEFAULT and MARKDOWN

    async def _resolve_chat_id(self, chat_id) -> int:
        if isinstance(chat_id, str):
            if chat_id in ("me", "self"):
                if self.me is None:
                    raise ValueError("'me' cannot be used before the client is started")
                return self.me.id
            username = chat_id.strip().lstrip("@")
            if not username:
                raise ValueError("empty username")
            chat = await self._call(self._client.resolve_username, username)
            if chat is None:
                raise ValueError(f"username @{username} not found")
            return json.loads(chat)["id"]
        return int(chat_id)

    # -- API methods ----------------------------------------------------------

    async def get_me(self) -> User:
        self._assert_started()
        return User._from_dict(json.loads(await self._call(self._client.get_me)))

    async def send_message(
        self,
        chat_id,
        text: str,
        parse_mode=None,
        entities=None,
        disable_web_page_preview: bool = None,
        disable_notification: bool = None,
        reply_to_message_id: int = None,
        schedule_date=None,
        protect_content: bool = None,
        reply_markup=None,
    ) -> Message:
        """Send a text message. Returns the sent Message."""
        self._assert_started()
        if not isinstance(text, str):
            text = str(text)

        chat_id = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._client.send_message,
            chat_id,
            text,
            self._parse_mode_string(parse_mode),
            reply_to_message_id,
            not bool(disable_web_page_preview),
        )
        return Message._from_dict(self, json.loads(payload))

    async def edit_message_text(
        self,
        chat_id,
        message_id: int,
        text: str,
        parse_mode=None,
        entities=None,
        disable_web_page_preview: bool = None,
    ):
        """Edit the text of a message. Returns None (PoC divergence, see README)."""
        self._assert_started()
        chat_id = await self._resolve_chat_id(chat_id)
        await self._call(
            self._client.edit_message_text,
            chat_id,
            int(message_id),
            text,
            self._parse_mode_string(parse_mode),
        )
        return None

    async def delete_messages(self, chat_id, message_ids, revoke: bool = True) -> bool:
        """Delete one or more messages. Returns True on success."""
        self._assert_started()
        if not isinstance(message_ids, list):
            message_ids = [message_ids]
        chat_id = await self._resolve_chat_id(chat_id)
        await self._call(
            self._client.delete_messages,
            chat_id,
            [int(m) for m in message_ids],
        )
        return True

    def set_parse_mode(self, parse_mode):
        self.parse_mode = parse_mode

    # -- handler management ---------------------------------------------------

    def add_handler(self, handler, group: int = 0):
        self.dispatcher.add_handler(handler, group)
        return handler

    def remove_handler(self, handler, group: int = 0):
        self.dispatcher.remove_handler(handler, group)

    def on_message(self, filters=None, group: int = 0):
        """Decorator registering a MessageHandler, like Pyrogram's."""

        def decorator(func):
            self.add_handler(MessageHandler(func, filters), group)
            return func

        return decorator

    # -- misc -------------------------------------------------------------------

    @property
    def id(self):
        return self.me.id if self.me else None

    @property
    def username(self):
        return self.me.username if self.me else None


async def idle():
    """Block until SIGINT/SIGTERM/SIGABRT is received (like pyrogram.idle)."""
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handler():
        stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGABRT):
        with contextlib.suppress(NotImplementedError, ValueError, OSError):
            loop.add_signal_handler(sig, handler)

    await stop.wait()
