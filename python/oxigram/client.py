"""The Pyrogram-compatible high-level client (DESIGN.md §4.4)."""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import json
import logging
import os
import pkgutil
import signal
from collections.abc import AsyncIterator, Coroutine
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol, overload

from . import bridge, errors
from .dispatcher import Dispatcher
from .enums import ParseMode
from .handlers import (
    CallbackQueryHandler,
    EditedMessageHandler,
    Handler,
    InlineQueryHandler,
    MessageHandler,
)
from .types import (
    ChatMember,
    ChatPermissions,
    ChatPrivileges,
    InlineKeyboardMarkup,
    Message,
    User,
)

if TYPE_CHECKING:
    from ._oxigram import PyClient as _PyClient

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
    "workers",
    "workdir",
    "parse_mode",
    "no_updates",
    "plugins",
}


class _DecoratorFactory(Protocol):
    """What ``@app.on_message(...)`` / ``@Client.on_message(...)`` look like."""

    def __call__(
        self, filters: Any | None = None, group: int = 0
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...


class _HybridDecorator:
    """The dual-natured ``on_*`` decorators (see ``Client.on_message``).

    ``@app.on_message(...)`` registers the handler on that client at once;
    ``@Client.on_message(...)`` (the plugin style) stashes it on the decorated
    function, where :meth:`Client.load_plugins` finds it. Both go through
    ``__get__``, which exposes the same ``(filters, group)`` call for instance
    and class access, so type checkers see one clean signature.
    """

    def __init__(self, handler_cls: type[Handler]) -> None:
        self._handler_cls = handler_cls

    def __get__(
        self,
        obj: Client | None,
        objtype: type[Client] | None = None,
    ) -> _DecoratorFactory:
        handler_cls = self._handler_cls

        def decorator_factory(filters: Any | None = None, group: int = 0):
            def decorator(func):
                if obj is not None:
                    obj.add_handler(handler_cls(func, filters), group)
                else:
                    if not hasattr(func, "handlers"):
                        func.handlers = []  # type: ignore[attr-defined]
                    func.handlers.append(  # type: ignore[attr-defined]
                        (handler_cls, func, filters, group)
                    )
                return func

            return decorator

        return decorator_factory


class Client:
    """A Telegram MTProto client, drop-in compatible with a Pyrogram bot."""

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
        self.workers: int = kwargs.get("workers") or WORKERS
        self.workdir: Path = Path(kwargs.get("workdir") or ".")
        self.parse_mode: Any = kwargs.get("parse_mode") or ParseMode.DEFAULT
        self.no_updates: bool = bool(kwargs.get("no_updates"))
        self.plugins: dict | None = kwargs.get("plugins")

        self.executor: ThreadPoolExecutor = ThreadPoolExecutor(
            self.workers, thread_name_prefix="Handler"
        )
        self.dispatcher = Dispatcher(self)

        self.loop: asyncio.AbstractEventLoop | None = None
        self.me: User | None = None
        self._native: Any = None
        self._client: _PyClient | None = None

    # -- lifecycle --------------------------------------------------------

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

    async def start(self, bot_token: str | None = None) -> Client:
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
            self._client = self._native.PyClient(self.api_id, self.api_hash, str(session_path))

            token = bot_token or self.bot_token
            if not await self._call(self._require_client().is_authorized):
                if not token:
                    raise errors.OxigramError(
                        "no bot token available; the PoC supports bot accounts only "
                        "(pass bot_token= or the TELEGRAM_BOT_TOKEN environment variable)"
                    )
                me = await self._call(self._require_client().sign_in_bot, token)
                if me:
                    log.info("Signed in as %s", json.loads(me).get("username"))

            if not self.no_updates:
                await self._call(self._require_client().start_updates, True)

            self.me = User._from_dict(json.loads(await self._call(self._require_client().get_me)))

            # Plugins load before the dispatcher starts consuming updates, so
            # no early update is lost (Pyrogram semantics).
            if self.plugins:
                count = self.load_plugins(self.plugins)
                log.info("Loaded %d handlers from plugins", count)

            await self.dispatcher.start()
            log.info("Client started (%s)", self.me.username if self.me else "?")
            return self
        except Exception:
            await self._hard_stop()
            raise

    async def stop(self, block: bool = True) -> Client:
        """Stop the client: cancel update pumping, sync state, disconnect."""
        if not self.is_started:
            raise ConnectionError("Client is already stopped")

        if block:
            await self._do_stop()
        else:
            self._require_loop().create_task(self._do_stop())

        return self

    async def _do_stop(self) -> None:
        # Pyrogram's shutdown order: stop feeding updates, let the dispatcher
        # drain (in-flight handlers may still send), only then disconnect.
        if self._client is not None:
            with contextlib.suppress(Exception):
                await self._call(self._client.stop, True)
            await self.dispatcher.stop()
            with contextlib.suppress(Exception):
                await self._call(self._client.stop, False)
        else:
            await self.dispatcher.stop()
        self._client = None
        log.info("Client stopped")

    async def _hard_stop(self) -> None:
        """Best-effort stop used when start() fails halfway."""
        if self._client is not None:
            with contextlib.suppress(Exception):
                await self._call(self._client.stop, False)
        self._client = None
        if self.dispatcher.worker_tasks or self.dispatcher.pump_task:
            with contextlib.suppress(Exception):
                await self.dispatcher.stop()

    async def __aenter__(self) -> Client:
        return await self.start()

    async def __aexit__(self, *args: Any) -> None:
        with contextlib.suppress(ConnectionError):
            await self.stop()

    def run(self, coroutine: Coroutine[Any, Any, Any] | None = None) -> None:
        """Start the client, idle until a signal, then stop.

        If a coroutine is passed, run it to completion instead (Pyrogram
        semantics).
        """
        if coroutine is not None:
            asyncio.run(coroutine)
            return
        asyncio.run(self._run_idle())

    async def _run_idle(self) -> None:
        if not self.is_started:
            await self.start()
        try:
            await idle()
        finally:
            with contextlib.suppress(ConnectionError):
                await self.stop()

    # -- plugin system (Pyrogram semantics) -----------------------------------

    def load_plugins(self, config: dict | None = None) -> int:
        """Import plugin modules and register their handlers.

        Mirrors Pyrogram: modules under ``config["root"]`` are imported
        (skipping ``config["exclude"]``) and every function carrying a
        ``handlers`` list (attached by the class-level ``@Client.on_*``
        decorators) gets registered.
        """
        config = config or self.plugins
        if not config:
            return 0

        root = config["root"]
        exclude = set(config.get("exclude") or [])
        package = importlib.import_module(root)

        modules = []
        for mod_info in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
            leaf = mod_info.name.rsplit(".", 1)[-1]
            if mod_info.name in exclude or leaf in exclude:
                continue
            modules.append(importlib.import_module(mod_info.name))

        registered = 0
        for module in modules:
            for attr in vars(module).values():
                handlers = getattr(attr, "handlers", None)
                if not callable(attr) or not handlers:
                    continue
                for handler_cls, func, flt, group in handlers:
                    self.add_handler(handler_cls(func, flt), group)
                    registered += 1
        return registered

    # -- native bridge ------------------------------------------------------

    async def _call(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        call = partial(fn, *args, **kwargs)
        try:
            return await self._require_loop().run_in_executor(self.executor, call)
        except Exception as e:
            if self._native is not None and isinstance(e, self._native.OxigramError):
                raise errors.from_native(str(e)) from e
            raise

    async def _fetch_update(self) -> dict | None:
        raw = await self._call(self._require_client().next_update)
        if raw is None:
            return None
        return json.loads(raw)

    def _parse_mode_string(self, parse_mode: Any) -> str:
        mode = parse_mode or self.parse_mode
        value = mode.value if hasattr(mode, "value") else mode
        if value in ("html", ParseMode.HTML.value):
            return "html"
        if value in ("disabled", ParseMode.DISABLED.value):
            return "none"
        return "markdown"  # DEFAULT and MARKDOWN

    def _reply_markup_json(self, reply_markup: Any) -> str | None:
        if reply_markup is None:
            return None
        if isinstance(reply_markup, InlineKeyboardMarkup):
            return reply_markup._to_native_json()
        if isinstance(reply_markup, list):
            return InlineKeyboardMarkup(reply_markup)._to_native_json()
        if hasattr(reply_markup, "_to_native_json"):
            return reply_markup._to_native_json()  # type: ignore[union-attr]
        raise TypeError(f"unsupported reply_markup {reply_markup!r}")

    async def _resolve_chat_id(self, chat_id: int | str) -> int:
        if isinstance(chat_id, str):
            if chat_id in ("me", "self"):
                if self.me is None or self.me.id is None:
                    raise ValueError("'me' cannot be used before the client is started")
                return int(self.me.id)
            username = chat_id.strip().lstrip("@")
            if not username:
                raise ValueError("empty username")
            chat = await self._call(self._require_client().resolve_username, username)
            if chat is None:
                raise ValueError(f"username @{username} not found")
            return json.loads(chat)["id"]
        return int(chat_id)

    # -- API methods ----------------------------------------------------------

    async def get_me(self) -> User:
        me = User._from_dict(json.loads(await self._call(self._require_client().get_me)))
        if me is None:
            raise errors.OxigramError("the native core returned an empty user")
        return me

    @overload
    async def get_users(self, user_ids: int) -> User: ...

    @overload
    async def get_users(self, user_ids: list[int]) -> list[User]: ...

    async def get_users(self, user_ids: int | list[int]) -> User | list[User]:
        """Fetch one or more users by id.

        A single id returns one User; a list of ids returns a list
        (Pyrogram semantics).
        """
        single = not isinstance(user_ids, list)
        ids = [int(u) for u in user_ids] if isinstance(user_ids, list) else [int(user_ids)]
        payload = await self._call(self._require_client().get_users, ids)
        users = [User._from_dict(user) or User() for user in json.loads(payload)]
        if not single:
            return users
        if not users:
            raise errors.OxigramError(f"the native core returned no user for id {ids[0]}")
        return users[0]

    async def send_message(
        self,
        chat_id: int | str,
        text: str,
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a text message. Returns the sent Message."""
        if not isinstance(text, str):
            text = str(text)

        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_message,
            resolved,
            text,
            self._parse_mode_string(parse_mode),
            reply_to_message_id,
            not bool(disable_web_page_preview),
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def send_photo(
        self,
        chat_id: int | str,
        photo: Any,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a photo. Returns the sent Message.

        ``photo`` accepts what Pyrogram does, resolved in its order: a local
        file path (``str`` / ``Path``), an HTTP(S) URL, a photo ``file_id``
        (e.g. ``message.photo.file_id``), or the raw bytes / a binary file
        object (its ``.name``, if any, names the upload).
        """
        file_name: str | None = None
        if isinstance(photo, Path):
            photo = str(photo)
        elif hasattr(photo, "read") and callable(photo.read):
            data = photo.read()
            if not isinstance(data, bytes):
                raise TypeError(f"unsupported photo {photo!r}: must be opened in binary mode")
            name = getattr(photo, "name", None)
            if isinstance(name, str):
                file_name = os.path.basename(name)
            photo = data

        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_photo,
            resolved,
            photo,
            file_name,
            caption or "",
            self._parse_mode_string(parse_mode),
            bool(has_spoiler),
            int(ttl_seconds) if ttl_seconds else None,
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def edit_message_text(
        self,
        chat_id: int | str,
        message_id: int,
        text: str,
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Edit the text of a message. Returns the edited Message."""
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().edit_message_text,
            resolved,
            int(message_id),
            text,
            self._parse_mode_string(parse_mode),
            not bool(disable_web_page_preview),
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def delete_messages(
        self,
        chat_id: int | str,
        message_ids: Any,
        revoke: bool = True,
    ) -> bool:
        """Delete one or more messages. Returns True on success."""
        if not isinstance(message_ids, list):
            message_ids = [message_ids]
        resolved = await self._resolve_chat_id(chat_id)
        await self._call(
            self._require_client().delete_messages,
            resolved,
            [int(m) for m in message_ids],
        )
        return True

    # -- callbacks and inline queries ------------------------------------------

    async def answer_callback_query(
        self,
        query_id: int,
        text: str | None = None,
        show_alert: bool = False,
        url: str | None = None,
        cache_time: int = 0,
    ) -> bool:
        """Answer an inline keyboard button press."""
        await self._call(
            self._require_client().answer_callback_query,
            int(query_id),
            text,
            bool(show_alert),
            url,
            int(cache_time),
        )
        return True

    async def answer_inline_query(
        self,
        query_id: int,
        results: list[Any],
        cache_time: int = 5,
        is_personal: bool = False,
        next_offset: str | None = None,
        switch_pm_text: str | None = None,
        switch_pm_parameter: str | None = None,
    ) -> bool:
        """Answer an inline query with a list of results (articles)."""
        from .types.inline import InlineQueryResultArticle

        payload: list[dict[str, Any]] = []
        for result in results:
            if isinstance(result, InlineQueryResultArticle):
                payload.append(result._to_result_dict(self.parse_mode))
            elif isinstance(result, dict):
                payload.append(result)
            else:
                raise TypeError(f"unsupported inline result {result!r}")

        await self._call(
            self._require_client().answer_inline_query,
            int(query_id),
            json.dumps(payload),
            int(cache_time),
            bool(is_personal),
            next_offset,
            switch_pm_text,
            switch_pm_parameter,
        )
        return True

    # -- chat administration -----------------------------------------------------

    async def get_chat_member(self, chat_id: int | str, user_id: int | str) -> ChatMember:
        """Get information about one member of a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        resolved_user = await self._resolve_chat_id(user_id)
        payload = await self._call(self._require_client().get_chat_member, resolved, resolved_user)
        return ChatMember._from_dict(json.loads(payload))

    async def get_chat_members_count(self, chat_id: int | str) -> int:
        """The number of members in a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        return int(await self._call(self._require_client().get_chat_members_count, resolved))

    async def get_chat_members(
        self,
        chat_id: int | str,
        limit: int = 0,
        filter: str | None = None,
        offset: int = 0,
    ) -> list[ChatMember]:
        """One page of chat members (see ``iter_chat_members`` for iteration)."""
        resolved = await self._resolve_chat_id(chat_id)
        page = limit if limit and limit > 0 else 200
        payload = await self._call(
            self._require_client().get_chat_members,
            resolved,
            filter,
            offset,
            page,
        )
        data = json.loads(payload)
        return [ChatMember._from_dict(member) for member in data["members"]]

    async def iter_chat_members(
        self,
        chat_id: int | str,
        limit: int = 0,
        filter: str | None = None,
    ) -> AsyncIterator[ChatMember]:
        """Iterate over the members of a chat, paging as needed."""
        offset = 0
        served = 0
        while True:
            members = await self.get_chat_members(chat_id, limit=200, filter=filter, offset=offset)
            if not members:
                return
            for member in members:
                if limit and served >= limit:
                    return
                yield member
                served += 1
            offset += len(members)
            if len(members) < 200:
                return

    async def ban_chat_member(
        self,
        chat_id: int | str,
        user_id: int | str,
        until_date: int | None = None,
    ) -> bool:
        """Ban (and kick) a member of a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        resolved_user = await self._resolve_chat_id(user_id)
        await self._call(
            self._require_client().ban_chat_member,
            resolved,
            resolved_user,
            int(until_date) if until_date else None,
        )
        return True

    async def unban_chat_member(self, chat_id: int | str, user_id: int | str) -> bool:
        """Unban a member of a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        resolved_user = await self._resolve_chat_id(user_id)
        await self._call(self._require_client().unban_chat_member, resolved, resolved_user)
        return True

    async def restrict_chat_member(
        self,
        chat_id: int | str,
        user_id: int | str,
        permissions: ChatPermissions | None = None,
        until_date: int | None = None,
    ) -> bool:
        """Restrict what a member of a chat can do (all-False = mute)."""
        resolved = await self._resolve_chat_id(chat_id)
        resolved_user = await self._resolve_chat_id(user_id)
        if permissions is None:
            permissions = ChatPermissions()
        await self._call(
            self._require_client().restrict_chat_member,
            resolved,
            resolved_user,
            json.dumps(permissions._to_dict()),
            int(until_date) if until_date else None,
        )
        return True

    async def promote_chat_member(
        self,
        chat_id: int | str,
        user_id: int | str,
        privileges: ChatPrivileges | None = None,
    ) -> bool:
        """Promote (or demote, with all-false privileges) a member."""
        resolved = await self._resolve_chat_id(chat_id)
        resolved_user = await self._resolve_chat_id(user_id)
        if privileges is None:
            privileges = ChatPrivileges()
        await self._call(
            self._require_client().promote_chat_member,
            resolved,
            resolved_user,
            json.dumps(privileges._to_dict()),
        )
        return True

    async def pin_chat_message(
        self,
        chat_id: int | str,
        message_id: int,
        both_sides: bool = False,
        silent: bool = False,
    ) -> bool:
        """Pin a message in a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        await self._call(
            self._require_client().pin_chat_message, resolved, int(message_id), both_sides, silent
        )
        return True

    async def unpin_chat_message(self, chat_id: int | str, message_id: int) -> bool:
        """Unpin one message of a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        await self._call(self._require_client().unpin_chat_message, resolved, int(message_id))
        return True

    async def unpin_all_chat_messages(self, chat_id: int | str) -> bool:
        """Unpin every message of a chat."""
        resolved = await self._resolve_chat_id(chat_id)
        await self._call(self._require_client().unpin_all_chat_messages, resolved)
        return True

    def set_parse_mode(self, parse_mode: Any) -> None:
        self.parse_mode = parse_mode

    # -- handler management ---------------------------------------------------

    def add_handler(self, handler: Any, group: int = 0) -> Any:
        self.dispatcher.add_handler(handler, group)
        return handler

    def remove_handler(self, handler: Any, group: int = 0) -> None:
        self.dispatcher.remove_handler(handler, group)

    # The on_* decorators are "hybrid", like Pyrogram's: on an instance they
    # register the handler right away; on the class (``@Client.on_message``
    # inside a plugin module) they stash it on the function for
    # :meth:`load_plugins` to pick up. Both paths share the exact same
    # ``(filters, group)`` signature — see ``_HybridDecorator``.

    on_message = _HybridDecorator(MessageHandler)
    on_edited_message = _HybridDecorator(EditedMessageHandler)
    on_callback_query = _HybridDecorator(CallbackQueryHandler)
    on_inline_query = _HybridDecorator(InlineQueryHandler)

    # -- misc -------------------------------------------------------------------

    @property
    def id(self) -> int | None:
        return self.me.id if self.me else None

    @property
    def username(self) -> str | None:
        return self.me.username if self.me else None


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
