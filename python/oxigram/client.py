"""The Pyrogram-compatible high-level client (DESIGN.md §4.4)."""

from __future__ import annotations

import asyncio
import contextlib
import getpass
import importlib
import inspect
import io
import json
import logging
import os
import pkgutil
import re
import signal
from collections.abc import AsyncIterator, Coroutine
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path
from time import time
from typing import TYPE_CHECKING, Any, Callable, ClassVar, Protocol, overload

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
from .parser import Parser
from .types import (
    ChatMember,
    ChatPermissions,
    ChatPrivileges,
    InlineKeyboardMarkup,
    Message,
    MessageEntity,
    SentCode,
    TermsOfService,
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
                if token:
                    me = await self._call(self._require_client().sign_in_bot, token)
                    if me:
                        log.info("Signed in as %s", json.loads(me).get("username"))
                else:
                    # No bot token: the interactive user flow (phone number,
                    # login code, 2FA password — Pyrogram's `authorize()`).
                    await self._authorize()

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
        """Call a native method, bridging both bridge generations.

        The M3 coroutine bridge returns pyo3 awaitables (driven by the tokio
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

        The M3 direct-dict hot path hands the schema v1 envelope over as a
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

    def _parse_mode_string(self, parse_mode: Any) -> str:
        mode = parse_mode or self.parse_mode
        value = mode.value if hasattr(mode, "value") else mode
        if value in ("html", ParseMode.HTML.value):
            return "html"
        if value in ("disabled", ParseMode.DISABLED.value):
            return "none"
        return "markdown"  # DEFAULT and MARKDOWN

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
        overrides the parse mode (text verbatim); otherwise the Pyrogram
        dialect parser (M2 conformance) runs client-side and the resulting
        entity list is shipped to the core as JSON.
        """
        if entities:
            serialized = [
                entity._to_native_dict() if hasattr(entity, "_to_native_dict") else dict(entity)
                for entity in entities
            ]
            return str(text), json.dumps(serialized)
        parsed = await Parser(self).parse(text, self._parse_mode_enum(parse_mode))
        if parsed["entities"]:
            return parsed["message"], json.dumps(parsed["entities"])
        return parsed["message"], None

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
        entities: list[MessageEntity] | None = None,
        disable_web_page_preview: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a text message. Returns the sent Message.

        The Pyrogram dialect parser (M2 conformance) runs here —
        ``parse_mode=ParseMode.DEFAULT`` parses Markdown *and* HTML together,
        ``MARKDOWN`` is strict Markdown, and ``entities`` overrides both.
        """
        if not isinstance(text, str):
            text = str(text)

        message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_message,
            resolved,
            message,
            self._parse_mode_string(parse_mode),
            reply_to_message_id,
            not bool(disable_web_page_preview),
            self._reply_markup_json(reply_markup),
            entities_json,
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

        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_photo,
            resolved,
            photo,
            file_name,
            caption,
            self._parse_mode_string(parse_mode),
            bool(has_spoiler),
            int(ttl_seconds) if ttl_seconds else None,
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
            entities_json,
        )
        return Message._from_dict(self, json.loads(payload))

    @staticmethod
    def _normalize_thumb(thumb: Any) -> Any:
        """A thumbnail argument as the native core wants it: a path str or
        bytes (file objects are read, like the media themselves)."""
        if thumb is None:
            return None
        if isinstance(thumb, Path):
            return str(thumb)
        read = getattr(thumb, "read", None)
        if callable(read):
            data = read()
            if not isinstance(data, bytes):
                raise TypeError(f"unsupported thumb {thumb!r}: must be opened in binary mode")
            return data
        return thumb

    def _normalize_media_input(
        self, media: Any, file_name: str | None, what: str
    ) -> tuple[Any, str | None]:
        """A media argument as (native input, file_name): Pyrogram's four
        kinds — path/`Path`, an HTTP(S) URL, a file_id, or a binary file
        object (read into bytes, named by the object's ``.name``)."""
        if isinstance(media, Path):
            return str(media), file_name
        if hasattr(media, "read") and callable(media.read):
            data = media.read()
            if not isinstance(data, bytes):
                raise TypeError(f"unsupported {what} {media!r}: must be opened in binary mode")
            name = getattr(media, "name", None)
            if file_name is None and isinstance(name, str):
                file_name = os.path.basename(name)
            return data, file_name
        return media, file_name

    async def send_document(
        self,
        chat_id: int | str,
        document: Any,
        thumb: Any | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        file_name: str | None = None,
        force_document: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> Message:
        """Send a document (a file, sent as-is). Returns the sent Message.

        ``document`` accepts what Pyrogram does: a local path, an HTTP(S)
        URL (Telegram fetches it), a document ``file_id``, or a binary
        file object. ``force_document`` stops Telegram from re-rendering
        media (e.g. a photo sent as a compressed file).
        """
        thumb = self._normalize_thumb(thumb)
        document, file_name = self._normalize_media_input(document, file_name, "document")
        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_document,
            resolved,
            document,
            thumb,
            file_name,
            caption,
            self._parse_mode_string(parse_mode),
            entities_json,
            bool(force_document),
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def send_video(
        self,
        chat_id: int | str,
        video: Any,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any | None = None,
        file_name: str | None = None,
        supports_streaming: bool = True,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> Message:
        """Send a video. Returns the sent Message."""
        thumb = self._normalize_thumb(thumb)
        video, file_name = self._normalize_media_input(video, file_name, "video")
        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_video,
            resolved,
            video,
            caption,
            self._parse_mode_string(parse_mode),
            entities_json,
            bool(has_spoiler),
            int(ttl_seconds) if ttl_seconds else None,
            float(duration or 0),
            int(width or 0),
            int(height or 0),
            thumb,
            file_name,
            bool(supports_streaming),
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def send_audio(
        self,
        chat_id: int | str,
        audio: Any,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        duration: int = 0,
        performer: str | None = None,
        title: str | None = None,
        thumb: Any | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> Message:
        """Send an audio file. Returns the sent Message."""
        thumb = self._normalize_thumb(thumb)
        audio, file_name = self._normalize_media_input(audio, file_name, "audio")
        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_audio,
            resolved,
            audio,
            caption,
            self._parse_mode_string(parse_mode),
            entities_json,
            int(duration or 0),
            performer,
            title,
            thumb,
            file_name,
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def send_voice(
        self,
        chat_id: int | str,
        voice: Any,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        duration: int = 0,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> Message:
        """Send a voice note. Returns the sent Message."""
        voice, _ = self._normalize_media_input(voice, None, "voice")
        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_voice,
            resolved,
            voice,
            caption,
            self._parse_mode_string(parse_mode),
            entities_json,
            int(duration or 0),
            bool(disable_notification),
            reply_to_message_id,
            self._reply_markup_json(reply_markup),
        )
        return Message._from_dict(self, json.loads(payload))

    async def send_animation(
        self,
        chat_id: int | str,
        animation: Any,
        caption: str = "",
        unsave: bool = False,
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: Any | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        schedule_date: Any | None = None,
        protect_content: bool | None = None,
        reply_markup: Any | None = None,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> Message:
        """Send an animation (GIF). Returns the sent Message.

        ``unsave=True`` drops the animation from the chat's saved ones, like
        Pyrogram's post-send ``messages.saveGif``.
        """
        thumb = self._normalize_thumb(thumb)
        animation, file_name = self._normalize_media_input(animation, file_name, "animation")
        caption, entities_json = await self._parse_text_entities(
            caption or "", parse_mode, caption_entities
        )
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().send_animation,
            resolved,
            animation,
            caption,
            bool(unsave),
            self._parse_mode_string(parse_mode),
            entities_json,
            bool(has_spoiler),
            float(duration or 0),
            int(width or 0),
            int(height or 0),
            thumb,
            file_name,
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
        entities: list[MessageEntity] | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Edit the text of a message. Returns the edited Message."""
        message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(
            self._require_client().edit_message_text,
            resolved,
            int(message_id),
            message,
            self._parse_mode_string(parse_mode),
            not bool(disable_web_page_preview),
            self._reply_markup_json(reply_markup),
            entities_json,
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

    # -- media download (M2's streaming download) --------------------------------

    def _downloadable_file_id(self, message: Any) -> str:
        """The file_id of a message's first downloadable media, probed in
        Pyrogram's fixed order (audio, document, photo, sticker, animation,
        video, voice, video_note, new_chat_photo)."""
        if isinstance(message, str):
            return message  # already a file_id
        for kind in (
            "audio",
            "document",
            "photo",
            "sticker",
            "animation",
            "video",
            "voice",
            "video_note",
            "new_chat_photo",
        ):
            media = getattr(message, kind, None)
            if media is not None and getattr(media, "file_id", None):
                return media.file_id
        raise ValueError("This message doesn't contain any downloadable media")

    _EXTENSION_BY_TYPE: ClassVar[dict[str, str]] = {
        "photo": ".jpg",
        "voice": ".ogg",
        "video": ".mp4",
        "animation": ".mp4",
        "video_note": ".mp4",
        "document": ".zip",
        "sticker": ".webp",
        "audio": ".mp3",
    }

    async def download_media(
        self,
        message: Any,
        file_name: str = "downloads/",
        in_memory: bool = False,
        block: bool = True,
        progress: Any | None = None,
        progress_args: tuple = (),
    ) -> str | io.BytesIO | None:
        """Download the media of a message (or a bare ``file_id``).

        Returns the absolute path of the written file, the bytes themselves
        (``in_memory=True``), or ``None`` when the download failed. The
        native core streams the chunks (grammers' iterator — DC migration
        and parallel big-file parts included).
        """
        file_id = self._downloadable_file_id(message)
        media = None if isinstance(message, str) else getattr(message, "media", None)

        directory, raw_name = os.path.split(file_name)
        kind: str | None = media if isinstance(media, str) else getattr(media, "value", None)
        media_file_name = None if isinstance(message, str) else getattr(message, "file_name", None)
        name: str = raw_name or media_file_name or ""
        directory = directory or "downloads"

        if in_memory:
            data = await self._call(self._require_client().download_media, file_id, None)
            buffer = io.BytesIO(data)
            fallback = self._EXTENSION_BY_TYPE.get(kind or "", ".unknown")
            buffer.name = name or f"downloads{fallback}"
            return buffer

        if not name:
            date = int(time())
            extension = (
                os.path.splitext(media_file_name)[1]
                if media_file_name
                else self._EXTENSION_BY_TYPE.get(kind or "", ".unknown")
            )
            name = "{kind}_{date}_{rand}{ext}".format(
                kind=kind or "file",
                date=datetime.fromtimestamp(date).strftime("%Y-%m-%d_%H-%M-%S"),
                rand=random_id(),
                ext=extension,
            )
        path = os.path.join(directory, name)
        os.makedirs(directory or ".", exist_ok=True)
        return await self._call(self._require_client().download_media, file_id, path)

    async def get_file(
        self,
        file_id: str,
        file_size: int = 0,
        limit: int = 0,
        offset: int = 0,
        chunk_size: int = 524288,
    ) -> AsyncIterator[bytes]:
        """Stream a file in chunks — the generator counterpart of
        ``download_media`` (Pyrogram's `get_file`): yields up to ``limit``
        chunks, ``offset`` chunks in.
        """
        served = 0
        chunk_offset = offset
        while True:
            chunk = await self._call(
                self._require_client().download_chunk,
                file_id,
                chunk_offset,
                chunk_size,
            )
            if not chunk:
                return
            yield chunk
            served += 1
            chunk_offset += 1
            if len(chunk) < chunk_size:
                return
            if limit and served >= limit:
                return

    # -- auth (M3: user accounts) --------------------------------------------

    async def send_code(self, phone_number: str) -> SentCode:
        """Request the login code for a user account (the classic phone
        flow, like Pyrogram 2.0.106). Returns the :class:`SentCode`."""
        phone_number = re.sub(r"[ +]", "", str(phone_number))
        payload = await self._call(self._require_client().send_code, phone_number)
        data = json.loads(payload)
        sent_code = SentCode._from_dict(data)
        if sent_code is None:
            raise errors.OxigramError("the native core returned an empty sent code")
        return sent_code

    async def sign_in(
        self,
        phone_number: str,
        phone_code_hash: str,
        phone_code: str,
    ) -> User | TermsOfService | bool:
        """Submit the login code.

        Returns the signed-in :class:`User`; the :class:`TermsOfService`
        (or ``False``) when the account does not exist yet (sign up with an
        official client first); raises :class:`SessionPasswordNeeded` when
        the account has 2FA — continue with :meth:`check_password`.
        """
        phone_number = re.sub(r"[ +]", "", str(phone_number))
        payload = await self._call(
            self._require_client().sign_in_user,
            phone_number,
            phone_code_hash,
            str(phone_code),
        )
        data = json.loads(payload)
        status = data.get("status")
        if status == "signed_in":
            user = User._from_dict(data.get("user"))
            assert user is not None
            return user
        if status == "sign_up_required":
            terms = data.get("terms")
            if not terms:
                return False
            parsed = TermsOfService._from_dict(terms)
            assert parsed is not None
            return parsed
        raise errors.OxigramError(f"unexpected sign-in status {status!r}")

    async def check_password(self, password: str) -> User:
        """Answer the 2FA password of a :class:`SessionPasswordNeeded`
        sign-in. Returns the signed-in :class:`User`."""
        payload = await self._call(self._require_client().check_password, str(password))
        user = User._from_dict(json.loads(payload))
        if user is None:
            raise errors.OxigramError("the native core returned an empty user")
        return user  # type: ignore[return-value]  # narrowed by the guard

    async def get_password_hint(self) -> str | None:
        """The hint of the pending 2FA password, if any."""
        return await self._call(self._require_client().get_password_hint)

    async def log_out(self) -> bool:
        """Log out of the account and remove the session file (Pyrogram's
        ``log_out``, named for what it is at 2.0.106)."""
        await self._call(self._require_client().sign_out)
        if self.is_started:
            with contextlib.suppress(ConnectionError):
                await self.stop()
        with contextlib.suppress(OSError):
            os.remove(str(self.workdir / f"{self.name}.oxigram.session"))
        return True

    async def _authorize(self) -> User:
        """The interactive login console flow, Pyrogram's ``authorize()``:
        phone number or bot token, then the code (and the 2FA password,
        hidden, or its recovery code)."""
        while True:
            value = await ainput("Enter phone number or bot token: ")
            if not value:
                continue
            if ":" in value:
                user = User._from_dict(
                    json.loads(await self._call(self._require_client().sign_in_bot, value))
                )
                assert user is not None
                return user

            try:
                self.phone_number = value
                sent_code = await self.send_code(value)
            except errors.RPCError as e:
                print(e.MESSAGE or e)
                self.phone_number = None
                continue
            break

        print(f"The confirmation code has been sent via {sent_code.type}")

        phone = self.phone_number
        assert phone is not None
        assert sent_code.phone_code_hash is not None
        while True:
            phone_code = await ainput("Enter confirmation code: ")
            if not phone_code:
                continue
            try:
                self.phone_code = phone_code
                signed_in = await self.sign_in(phone, sent_code.phone_code_hash, phone_code)
            except errors.SessionPasswordNeeded:
                print("The two-step verification is enabled and a password is required")
                while True:
                    hint = await self.get_password_hint()
                    if hint:
                        print(f"Password hint: {hint}")
                    password = await ainput("Enter password (empty to recover): ", hide=True)
                    if not password:
                        confirm = await ainput("Confirm password recovery (y/n): ")
                        if confirm.lower() != "y":
                            continue
                        print("Password recovery is not supported by this flow yet")
                        continue
                    try:
                        return await self.check_password(password)
                    except errors.RPCError as e:
                        print(e.MESSAGE or e)
                        continue
            except errors.RPCError as e:
                print(e.MESSAGE or e)
                continue

            if isinstance(signed_in, User):
                return signed_in
            # sign-up required — a third-party client cannot register
            raise errors.OxigramError(
                "this account does not exist yet; sign up with an official "
                "Telegram client first (Pyrogram's sign_up is out of scope)"
            )

    # -- raw TL escape hatch (M3) ----------------------------------------------

    async def resolve_peer(self, peer_id: int | str) -> Any:
        """Get the InputPeer of a known peer id (Pyrogram's ``resolve_peer``).

        Intended for raw :meth:`invoke` calls: the returned object is a
        raw type (``raw.types.InputPeerUser`` / ``InputPeerChat`` /
        ``InputPeerChannel``) carrying the peer's access hash, ready to be
        passed into any raw function.

        ``peer_id`` can be a marked chat id (``int``), a username
        (``str``) or ``"me"``/``"self"``. Phone numbers are not supported:
        Pyrogram resolves those from its own session storage, which oxigram
        does not keep, so they raise :class:`PeerIdInvalid` — the same
        error Pyrogram raises for an unknown number.

        Raises:
            ConnectionError: the client is not started.
            PeerIdInvalid: the peer cannot be resolved (never seen,
                deleted account, wrong prefix).
        """
        from . import raw as _raw

        self._require_client()

        if isinstance(peer_id, str):
            # Pyrogram's contract: the "self"/"me" strings are the
            # logged-in account.
            if peer_id in ("self", "me"):
                return _raw.types.InputPeerSelf()

            # Pyrogram's cleaning: @, + and whitespace stripped, then
            # lowercased. A digit string left over is a phone number;
            # those are resolved from Pyrogram's own session storage,
            # which oxigram does not keep, so the lookup misses the same
            # way Pyrogram's does for an unknown number.
            cleaned = re.sub(r"[@+\s]", "", peer_id.lower())
            try:
                int(cleaned)
            except ValueError:
                peer_id = cleaned  # a username — resolved below
            else:
                raise errors.PeerIdInvalid()

        resolved = await self._resolve_chat_id(peer_id)
        payload = json.loads(await self._call(self._require_client().resolve_peer, resolved))
        kind = payload.get("type")
        if kind == "user":
            return _raw.types.InputPeerUser(
                user_id=payload["id"], access_hash=payload["access_hash"]
            )
        if kind == "chat":
            return _raw.types.InputPeerChat(chat_id=payload["id"])
        if kind == "channel":
            return _raw.types.InputPeerChannel(
                channel_id=payload["id"], access_hash=payload["access_hash"]
            )
        if kind == "self":
            return _raw.types.InputPeerSelf()
        raise errors.OxigramError(f"unrecognized peer type {kind!r}")

    async def invoke(self, query: Any) -> Any:
        """Invoke a raw TL function object (``oxigram.raw.functions.…`` /
        ``pyrogram.raw.functions.…``) and return the parsed response object
        — the escape hatch for anything the typed surface does not cover.
        """
        from . import raw as _raw

        if not hasattr(query, "write"):
            raise TypeError(f"invoke() expects a raw function object, got {type(query).__name__}")
        request = query.write()
        response_id, body = await self._call(self._require_client().raw_invoke, request)
        return _raw.read_object(response_id, body)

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
