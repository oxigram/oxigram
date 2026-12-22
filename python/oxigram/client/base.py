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
import logging
import os
import platform
import re
import signal
import sys
from collections.abc import Awaitable, Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar, cast

from .. import bridge, errors
from ..dispatcher import Dispatcher
from ..enums import ParseMode
from ..handlers import DisconnectHandler
from ..parser import Parser
from ..types import (
    Chat,
    EphemeralMessageParameters,
    ForceReply,
    InlineKeyboardMarkup,
    InputRichMessage,
    LinkPreviewOptions,
    Message,
    MessageEntity,
    Poll,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    ReplyParameters,
    SuggestedPostParameters,
    User,
)
from ..types.reply_keyboard import ReplyMarkup
from ..types.rich_text import _rich_text_native
from ..utils import datetime_to_timestamp
from ._progress import UploadProgress

if TYPE_CHECKING:
    from datetime import datetime

    from .._oxigram import PyClient as _PyClient

    # `ClientBase` is only ever mixed into `Client` (see `client/__init__.py`);
    # `self` in its methods *is* the assembled class at runtime.
    from . import Client

log = logging.getLogger(__name__)

_T = TypeVar("_T")

# A link in a text, for link preview sizes picked without a URL.
_URL = re.compile(r"https?://[^\s]+", re.IGNORECASE)


WORKERS: int = min(32, (os.cpu_count() or 1) + 4)


def _oxigram_version() -> str:
    from .. import __version__

    return __version__


# Pyrogram's constructor kwargs; the ones oxigram does not implement are
# accepted and ignored with a warning so existing bots keep running.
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
    "catch_up",
    "takeout",
    "sleep_threshold",
    "hide_password",
    "max_concurrent_transmissions",
}
_IGNORED_KWARGS = _KNOWN_KWARGS - {
    # SOCKS5 only; other schemes warn when connecting
    "proxy",
    "test_mode",
    "session_string",
    "in_memory",
    "app_version",
    "device_model",
    "system_version",
    "lang_code",
    "ipv6",
    "sleep_threshold",
    # uploads and downloads are paced by the native core
    "max_concurrent_transmissions",
    "bot_token",
    "phone_number",
    "phone_code",
    "password",
    "hide_password",
    "workers",
    "workdir",
    "parse_mode",
    "no_updates",
    "catch_up",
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


def script_dir() -> Path:
    """The directory of the script Python was started with (Pyrogram's
    base for the session file and downloads): relative when the script
    was named by a relative path, ``.`` in an interactive session."""
    argv = getattr(sys, "argv", None) or [""]
    return Path(argv[0]).parent


class ClientBase:
    """The state and plumbing shared by every `Client` method."""

    # What `initConnection` reports by default (Telegram lists it among the
    # account's sessions), as Pyrogram computes it, naming oxigram.
    APP_VERSION = f"oxigram {_oxigram_version()}"
    DEVICE_MODEL = f"{platform.python_implementation()} {platform.python_version()}"
    SYSTEM_VERSION = f"{platform.system()} {platform.release()}"
    LANG_CODE = "en"
    # Flood waits up to this many seconds are slept through, then raised.
    SLEEP_THRESHOLD = 10
    # Whether the client keeps Pyrogram 2.0.106's view of messages and
    # updates; on for the shims' `Client` (see `client/legacy.py`).
    _legacy: bool = False

    # t.me/+hash and t.me/joinchat/hash invite links; group 1 is the hash.
    INVITE_LINK_RE = re.compile(
        r"^(?:https?://)?(?:www\.)?(?:t(?:elegram)?\.(?:org|me|dog)/(?:joinchat/|\+))([\w-]+)$"
    )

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
                log.warning("Client argument %r is accepted but has no effect in oxigram", key)

        self.bot_token: str | None = kwargs.get("bot_token")
        self.phone_number: str | None = kwargs.get("phone_number")
        self.phone_code: str | None = kwargs.get("phone_code")
        self.password: str | None = kwargs.get("password")
        self.hide_password: bool = bool(kwargs.get("hide_password"))
        self.workers: int = kwargs.get("workers") or WORKERS
        workdir = kwargs.get("workdir")
        if not workdir and self._legacy:
            workdir = self._legacy_workdir()
        self.workdir: Path = Path(workdir or ".")
        self.parse_mode: ParseMode | None = kwargs.get("parse_mode") or ParseMode.DEFAULT
        self.no_updates: bool = bool(kwargs.get("no_updates"))
        self.catch_up: bool = bool(kwargs.get("catch_up"))
        self.plugins: dict | None = kwargs.get("plugins")
        self.app_version: str = kwargs.get("app_version") or self.APP_VERSION
        self.device_model: str = kwargs.get("device_model") or self.DEVICE_MODEL
        self.system_version: str = kwargs.get("system_version") or self.SYSTEM_VERSION
        self.lang_code: str = (kwargs.get("lang_code") or self.LANG_CODE).lower()
        self.ipv6: bool = bool(kwargs.get("ipv6"))
        self.proxy: dict[str, Any] | None = kwargs.get("proxy")
        self.test_mode: bool = bool(kwargs.get("test_mode"))
        threshold = kwargs.get("sleep_threshold")
        self.sleep_threshold: int = self.SLEEP_THRESHOLD if threshold is None else threshold
        self.session_string: str | None = kwargs.get("session_string")
        self.in_memory: bool = bool(kwargs.get("in_memory"))

        self.executor: ThreadPoolExecutor = ThreadPoolExecutor(
            self.workers, thread_name_prefix="Handler"
        )
        self.dispatcher = Dispatcher(cast("Client", self))

        self.loop: asyncio.AbstractEventLoop | None = None
        self.me: User | None = None
        # Parsed messages by (chat id, message id); `Message._parse` reads it
        # before fetching a replied-to message over the wire.
        self.message_cache: Cache = Cache(10000)
        # strong references to fire-and-forget tasks (block=False calls)
        self._background_tasks: set[asyncio.Task] = set()
        self._client: _PyClient | None = None
        # Set by `initialize`, cleared by `terminate`: updates are handled.
        self.is_initialized = False
        # The DisconnectHandler callback, called with the client on stop.
        self.disconnect_handler: Callable[..., Any] | None = None
        # (handler, group) pairs `initialize` loaded from the plugins.
        self._plugin_handlers: list[tuple[Any, int]] = []

    def _legacy_workdir(self) -> Path:
        """Pyrogram's default workdir: the script's directory. Earlier
        oxigram versions used the current directory for shim clients too,
        so a session file found only there keeps being used (nobody is
        logged out by the change)."""
        directory = script_dir()
        session = f"{self.name}.session"
        if not (directory / session).exists() and Path(session).exists():
            return Path(".")
        return directory

    def _chat(self, data: dict[str, Any]) -> Chat:
        """A schema ``chat`` as a Chat bound to this client."""
        chat = Chat._from_dict(data)
        if chat is None:
            raise errors.OxigramError("the native core returned no chat")
        return chat._bind(cast("Client", self))

    # -- lifecycle state --------------------------------------------------------

    @property
    def is_connected(self) -> bool:
        """Whether the client is connected (see :meth:`connect`)."""
        return self._client is not None

    # oxigram's earlier name for `is_connected`.
    is_started = is_connected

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

    def set_parse_mode(self, parse_mode: ParseMode | None) -> None:
        """Set how text and captions are parsed when a method gets no ``parse_mode``.

        A ``parse_mode`` passed to a method still wins for that call.

        Args:
            parse_mode: The new default; ``None`` restores
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML).

        Example:
            ```python
            from oxigram import enums

            app.set_parse_mode(enums.ParseMode.HTML)
            await app.send_message("me", "<b>bold</b>, and **this stays as typed**")
            ```
        """
        self.parse_mode = parse_mode

    def _parse_mode_enum(self, parse_mode: ParseMode | None) -> ParseMode:
        """``parse_mode``, else the client default, as a `ParseMode`. The
        members' string values are accepted too (and ``"none"`` for
        ``DISABLED``)."""
        mode = parse_mode or self.parse_mode or ParseMode.DEFAULT
        if mode == "none":
            return ParseMode.DISABLED
        try:
            return ParseMode(mode)
        except ValueError:
            raise ValueError(f"Invalid parse mode {mode!r}") from None

    async def _parse_text_entities(
        self, text: str, parse_mode: ParseMode | None, entities: list[MessageEntity] | None
    ) -> tuple[str, list[dict[str, Any]] | None]:
        """The text and its entities as the core takes them (``None`` for
        plain text). An ``entities`` list overrides the parse mode and keeps
        the text verbatim, as in Pyrogram's `parse_text_entities`. Parsed mentions of users the
        session cannot resolve are dropped; given ones raise PeerIdInvalid."""
        if entities:
            serialized = [
                entity._to_native_dict() if isinstance(entity, MessageEntity) else dict(entity)
                for entity in entities
            ]
            for entity in serialized:
                # as in Pyrogram, mentioning a user the session never saw
                # raises PeerIdInvalid
                if entity.get("type") == "text_mention" and entity.get("user_id") is not None:
                    await cast("Client", self).resolve_peer(entity["user_id"])
            return str(text), serialized
        parsed = await Parser(cast("Client", self)).parse(text, self._parse_mode_enum(parse_mode))
        if parsed["entities"]:
            return parsed["message"], parsed["entities"]
        return parsed["message"], None

    async def _reply_markup(self, reply_markup: ReplyMarkup | None) -> dict[str, Any] | None:
        """The markup as the core takes it; ``user_id`` and ``login_url``
        buttons get their user's access hash, which the core needs and
        cannot look up itself."""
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
                await self._resolve_inline_button(button)
        return native

    async def _resolve_inline_button(self, button: dict[str, Any]) -> None:
        """Give an inline button's core JSON the access hashes it needs:
        its user's (``user_id``) or its login bot's (``login_url``)."""
        if "user_id" in button:
            peer = await cast("Client", self).resolve_peer(button["user_id"])
            button["access_hash"] = getattr(peer, "access_hash", 0)
        login = button.get("login_url")
        if login is not None and "bot_username" in login:
            bot = await cast("Client", self).resolve_peer(login.pop("bot_username"))
            if hasattr(bot, "user_id"):  # else the account itself ("me")
                login["bot_id"] = bot.user_id
                login["bot_access_hash"] = bot.access_hash

    async def _rich_message(
        self, rich_message: InputRichMessage
    ) -> tuple[dict[str, Any], list[Any]]:
        """A rich message as the core takes it, with the files it names
        (see :meth:`InputRichMessage._to_native`); its buttons get the
        access hashes they need."""
        if not isinstance(rich_message, InputRichMessage):
            raise TypeError(f"unsupported rich_message {rich_message!r}: use an InputRichMessage")
        native, media = rich_message._to_native()

        async def walk(value: Any) -> None:
            if isinstance(value, list):
                for item in value:
                    await walk(item)
            elif isinstance(value, dict):
                button = value.get("button")
                if isinstance(button, dict):
                    await self._resolve_inline_button(button)
                for item in value.values():
                    await walk(item)

        await walk(native.get("blocks"))
        return native, media

    async def _send_options(
        self,
        reply_to_message_id: int | None,
        message_thread_id: int | None = None,
        reply_parameters: ReplyParameters | None = None,
        *,
        message_effect_id: int | None = None,
        invert_media: bool | None = None,
        disable_notification: bool | None = None,
        schedule_date: datetime | None = None,
        protect_content: bool | None = None,
        business_connection_id: str | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        direct_messages_topic_id: int | None = None,
        suggested_post_parameters: SuggestedPostParameters | None = None,
        ephemeral_message_parameters: EphemeralMessageParameters | None = None,
    ) -> dict[str, Any] | None:
        """A send's options as the core's ``send_options`` (``None`` for a
        plain send): ``reply_to``, the reply target, ``effect_id``,
        the message effect, ``invert_media``, a caption shown above the
        media (or a link preview above the text), the delivery flags
        ``disable_notification``, ``schedule_date`` and ``protect_content``,
        ``business_connection_id``, the business connection to send
        through, the paid sends ``allow_paid_broadcast`` and
        ``paid_message_star_count``, and, in a channel's direct messages
        chat, ``direct_messages_topic_id`` and ``suggested_post``, and
        ``ephemeral``, an ephemeral send's receiver and callback query. Options
        left out are not sent at all, so a Pyrogram-style call sends what it
        always did."""
        options: dict[str, Any] = {}
        if disable_notification:
            options["disable_notification"] = True
        if schedule_date is not None:
            options["schedule_date"] = datetime_to_timestamp(schedule_date)
        if protect_content:
            options["protect_content"] = True
        reply = await self._reply_to(reply_to_message_id, message_thread_id, reply_parameters)
        if reply is not None:
            options["reply_to"] = reply
        if message_effect_id:
            options["effect_id"] = int(message_effect_id)
        if invert_media:
            options["invert_media"] = True
        if business_connection_id:
            options["business_connection_id"] = business_connection_id
        if allow_paid_broadcast:
            options["allow_paid_broadcast"] = True
        if paid_message_star_count:
            options["paid_message_star_count"] = int(paid_message_star_count)
        if direct_messages_topic_id:
            options["direct_messages_topic_id"] = int(direct_messages_topic_id)
        if suggested_post_parameters is not None:
            price = suggested_post_parameters.price
            options["suggested_post"] = {
                "price": None
                if price is None
                else {"currency": price.currency, "amount": int(price.amount)},
                "send_date": datetime_to_timestamp(suggested_post_parameters.send_date),
            }
        if ephemeral_message_parameters is not None:
            ephemeral = ephemeral_message_parameters
            receiver = ephemeral.receiver_user_id
            options["ephemeral"] = {
                "receiver_user_id": None
                if receiver is None
                else await self._resolve_chat_id(receiver),
                "callback_query_id": None
                if ephemeral.callback_query_id is None
                else int(ephemeral.callback_query_id),
                "replace_callback_query_message": bool(ephemeral.replace_callback_query_message),
            }
        return options or None

    async def _reply_to(
        self,
        reply_to_message_id: int | None,
        message_thread_id: int | None,
        reply_parameters: ReplyParameters | None,
    ) -> dict[str, Any] | None:
        """A send's reply target (``None`` for none): the message replied
        to, by id or as ``reply_parameters`` (another chat, a quote), and
        the forum topic to post in."""
        if reply_parameters is not None and reply_to_message_id is not None:
            raise ValueError("pass reply_to_message_id or reply_parameters, not both")
        reply: dict[str, Any] = {
            "message_id": reply_to_message_id,
            "message_thread_id": message_thread_id,
        }
        if reply_parameters is not None:
            reply["message_id"] = reply_parameters.message_id
            if reply_parameters.ephemeral_message_id is not None:
                reply["ephemeral_message_id"] = int(reply_parameters.ephemeral_message_id)
            if reply_parameters.chat_id is not None:
                reply["chat_id"] = await self._resolve_chat_id(reply_parameters.chat_id)
            if reply_parameters.quote is not None:
                # plain text unless a parse mode is asked for explicitly
                mode = reply_parameters.quote_parse_mode or ParseMode.DISABLED
                quote, entities = await self._parse_text_entities(
                    reply_parameters.quote, mode, reply_parameters.quote_entities
                )
                reply["quote"] = quote
                reply["quote_entities"] = entities
            if reply_parameters.quote_rich_texts is not None:
                reply["quote_rich_texts"] = [
                    _rich_text_native(text) for text in reply_parameters.quote_rich_texts
                ]
            reply["quote_position"] = reply_parameters.quote_position
        if (
            reply["message_id"] is None
            and reply["message_thread_id"] is None
            and reply.get("ephemeral_message_id") is None
        ):
            return None
        return reply

    @staticmethod
    def _link_preview(
        text: str,
        entities: list[dict[str, Any]] | None,
        disable_web_page_preview: bool | None,
        link_preview_options: LinkPreviewOptions | None,
    ) -> tuple[bool, bool, dict[str, Any] | None]:
        """A text send's or edit's link preview: whether to build one,
        whether it goes above the text, and the core's ``web_page``
        when the caller picked its URL or size. Sizes without a URL apply
        to the text's first link."""
        if link_preview_options is None:
            return not disable_web_page_preview, False, None
        if disable_web_page_preview is not None:
            raise ValueError("pass disable_web_page_preview or link_preview_options, not both")
        options = link_preview_options
        if options.is_disabled:
            return False, False, None
        url = options.url
        if url is None and (options.prefer_small_media or options.prefer_large_media):
            links = [
                entity["url"] for entity in entities or () if entity.get("type") == "text_link"
            ]
            found = _URL.search(text)
            url = links[0] if links else found.group(0) if found else None
        web_page: dict[str, Any] | None = None
        if url is not None:
            web_page = {
                "url": url,
                "prefer_small_media": bool(options.prefer_small_media),
                "prefer_large_media": bool(options.prefer_large_media),
            }
        return True, bool(options.show_above_text), web_page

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
        return chat["id"]

    # -- native bridge ------------------------------------------------------------

    async def _call(self, fn: Callable[..., Awaitable[_T]], *args: Any, **kwargs: Any) -> _T:
        """Await a native method, mapping its ``OxigramError`` onto the
        Pyrogram error hierarchy."""
        try:
            return await fn(*args, **kwargs)
        except bridge.load_native().OxigramError as e:
            raise errors.from_native(str(e)) from e

    async def _send(
        self, method: Callable[..., Awaitable[dict[str, Any]]], chat_id: int | str, *args: Any
    ) -> Message:
        """Call a native send or edit with the resolved ``chat_id`` followed
        by ``args``, and parse the message it returns."""
        payload = await self._call(method, await self._resolve_chat_id(chat_id), *args)
        return await Message._parse(cast("Client", self), payload)

    async def _send_upload(
        self,
        method: Callable[..., Awaitable[dict[str, Any]]],
        chat_id: int | str,
        *args: Any,
        progress: Callable[..., Any] | None,
        progress_args: tuple = (),
    ) -> Message | None:
        """`_send` for a native sender that uploads: ``progress(current,
        total, *progress_args)`` follows the upload, and a callback that
        stops the transmission makes the send return None, as in Pyrogram."""
        if progress is None:
            return await self._send(method, chat_id, *args)
        reporter = UploadProgress(
            asyncio.get_running_loop(), progress, progress_args, self.executor
        )
        try:
            return await self._send(partial(method, progress=reporter), chat_id, *args)
        except Exception:
            if reporter.stopped:
                return None
            raise
        finally:
            await reporter.drain()

    async def _send_vote(self, chat_id: int | str, message_id: int, options: list[bytes]) -> Poll:
        """Vote with the given options' data (none retracts) and return the
        updated poll, refetched when Telegram's reply does not carry it."""
        payload = await self._call(
            self._require_client().send_vote,
            await self._resolve_chat_id(chat_id),
            message_id,
            options,
        )
        poll = Poll._from_dict(payload) if payload else None
        if poll is None:
            fetched: Any = await cast("Client", self).get_messages(chat_id, message_id)
            poll = fetched.poll if fetched is not None else None
        if poll is None:
            raise errors.OxigramError(f"message {message_id} holds no poll")
        return poll

    async def _fetch_updates(self) -> list[dict] | None:
        """The update envelopes that are ready (schema v1 dicts, at least one),
        or ``None`` once the core has stopped. They carry the raw TL only
        while a raw handler is registered."""
        return await self._call(
            self._require_client().next_updates, with_raw=self.dispatcher.wants_raw
        )

    # -- handler registry -----------------------------------------------------------

    def add_handler(self, handler: Any, group: int = 0) -> Any:
        """Register a handler for updates.

        The ``on_*`` decorators (:meth:`Client.on_message`, ...) call this for you;
        use it to register handlers built by hand. Groups run in ascending order.
        Within a group, an update goes to the first handler whose filters match,
        then on to the next group. A :class:`~oxigram.handlers.DisconnectHandler`
        isn't put in a group: it becomes the client's one disconnect callback,
        replacing any other.

        Args:
            handler: The handler, such as a
                :class:`~oxigram.handlers.MessageHandler`.
            group: The group to add it to.

        Returns:
            The handler, to pass to :meth:`Client.remove_handler` later.

        Example:
            ```python
            from oxigram import filters
            from oxigram.handlers import MessageHandler


            async def echo(client, message):
                await message.reply(message.text)

            handler = app.add_handler(MessageHandler(echo, filters.private), group=1)
            ```
        """
        if isinstance(handler, DisconnectHandler):
            self.disconnect_handler = handler.callback
        else:
            self.dispatcher.add_handler(handler, group)
        return handler

    def remove_handler(self, handler: Any, group: int = 0) -> None:
        """Unregister a handler added with :meth:`Client.add_handler`.

        Removing a :class:`~oxigram.handlers.DisconnectHandler` clears the
        client's disconnect callback, whatever the group.

        Args:
            handler: The handler to remove.
            group: The group it was added to.

        Raises:
            ValueError: When the group doesn't exist, or the handler isn't in it.

        Example:
            ```python
            handler = app.add_handler(MessageHandler(echo, filters.private), group=1)
            ...
            app.remove_handler(handler, group=1)
            ```
        """
        if isinstance(handler, DisconnectHandler):
            self.disconnect_handler = None
        else:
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
    call = partial(getpass.getpass if hide else input, prompt)
    return await asyncio.get_running_loop().run_in_executor(None, call)


async def idle() -> None:
    """Wait until the process is asked to stop.

    Blocks until the process receives SIGINT (Ctrl+C), SIGTERM or SIGABRT,
    leaving started clients to handle updates meanwhile. :meth:`Client.run`
    uses it; call it yourself when you start and stop clients by hand. Like
    the client methods, it can be called without ``await`` from synchronous
    code. Exported as ``oxigram.idle``.

    Example:
        ```python
        from oxigram import Client, idle

        app = Client("my_bot", api_id=12345, api_hash="...", bot_token="...")


        async def main():
            await app.start()
            await idle()
            await app.stop()
        ```
    """
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handler() -> None:
        stop.set()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGABRT):
        with contextlib.suppress(NotImplementedError, ValueError, OSError):
            loop.add_signal_handler(sig, handler)

    await stop.wait()


async def compose(clients: Iterable[Client], sequential: bool = False) -> None:
    """Run several clients together until the process is asked to stop.

    Starts every client, waits in :func:`~oxigram.idle` until SIGINT, SIGTERM
    or SIGABRT, then stops them all (also when waiting is interrupted by an
    error). Like the client methods, it can be called without ``await`` from
    synchronous code. Exported as ``oxigram.compose``.

    Args:
        clients: The clients to run.
        sequential: Start the clients one after another, and stop them the same
            way, instead of all at once.

    Example:
        ```python
        from oxigram import Client, compose

        bot = Client("bot", api_id=12345, api_hash="...", bot_token="...")
        user = Client("user", api_id=12345, api_hash="...")


        async def main():
            await compose([bot, user])

        # or, in a plain script, without an event loop
        compose([bot, user])
        ```
    """
    clients = list(clients)

    async def each(method: str) -> None:
        calls = (getattr(client, method)() for client in clients)
        if sequential:
            for call in calls:
                await call
        else:
            await asyncio.gather(*calls)

    await each("start")
    try:
        await idle()
    finally:
        await each("stop")
