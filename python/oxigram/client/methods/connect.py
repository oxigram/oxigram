"""`Client.connect` — open the session, without signing in or updates."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from ... import bridge, session_string

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def connect(self: Client) -> bool:
    """Open the session and connect to Telegram, without signing in.

    This is the first step of :meth:`Client.start`, which also signs in and
    starts handling updates. Use it directly to drive the sign-in yourself
    (:meth:`Client.send_code`, :meth:`Client.sign_in`, ...) and then call
    :meth:`Client.initialize`.

    The session is Pyrogram's ``{name}.session`` sqlite file in ``workdir``,
    which Pyrogram can open too; with ``session_string`` or ``in_memory`` it is
    kept in memory instead. A ``proxy`` is used only if its scheme is
    ``socks5``; any other scheme is ignored with a warning and the client
    connects directly.

    Returns:
        ``True`` if the session is already signed in, ``False`` otherwise.

    Raises:
        ConnectionError: When the client is already connected.
        ValueError: When ``api_id`` or ``api_hash`` is missing, or a SOCKS5
            ``proxy`` lacks its hostname or port.

    Example:
        ```python
        if not await app.connect():
            sent = await app.send_code("+1 555 010 0000")
            await app.sign_in("+1 555 010 0000", sent.phone_code_hash, input("Code: "))
        await app.initialize()
        ```
    """
    if self.is_connected:
        raise ConnectionError("Client is already connected")
    if not self.api_id or not self.api_hash:
        raise ValueError("api_id and api_hash are required (get yours at https://my.telegram.org)")

    self.loop = asyncio.get_running_loop()
    native = bridge.load_native()
    # As in Pyrogram: a session string or ``in_memory`` keeps the session in
    # memory; otherwise it is the ``{name}.session`` file in ``workdir``.
    session_path: str | None = None
    if not (self.session_string or self.in_memory):
        self.workdir.mkdir(parents=True, exist_ok=True)
        session_path = str(self.workdir / f"{self.name}.session")
    self._client = native.PyClient(
        self.api_id,
        self.api_hash,
        session_path,
        device_model=self.device_model,
        system_version=self.system_version,
        app_version=self.app_version,
        lang_code=self.lang_code,
        ipv6=self.ipv6,
        sleep_threshold=max(0, int(self.sleep_threshold)),
        proxy_url=_proxy_url(self.proxy),
        test_mode=self.test_mode,
        session_string=_session_string_fields(self.session_string),
    )
    return bool(await self._call(self._require_client().is_authorized))


def _proxy_url(proxy: dict[str, Any] | None) -> str | None:
    """A Pyrogram ``proxy`` dict (``scheme``, ``hostname``, ``port``,
    ``username``, ``password``) as the core's proxy URL. The core speaks
    SOCKS5 only: another scheme is ignored with a warning, as oxigram
    ignored every proxy before."""
    if not proxy:
        return None
    scheme = str(proxy.get("scheme", "")).lower()
    if scheme != "socks5":
        log.warning("proxy scheme %r is not supported (only socks5); connecting directly", scheme)
        return None
    hostname, port = proxy.get("hostname"), proxy.get("port")
    if not hostname or not port:
        raise ValueError("a proxy needs its hostname and port")
    host = f"[{hostname}]" if ":" in str(hostname) else str(hostname)
    credentials = ""
    if proxy.get("username"):
        credentials = quote(str(proxy["username"]), safe="")
        if proxy.get("password"):
            credentials += ":" + quote(str(proxy["password"]), safe="")
        credentials += "@"
    return f"socks5://{credentials}{host}:{int(port)}"


def _session_string_fields(text: str | None) -> session_string.SessionString | None:
    """The fields of a Pyrogram session string (a tuple, as the core takes
    them)."""
    return session_string.unpack(text) if text else None
