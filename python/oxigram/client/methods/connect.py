"""`Client.connect` — open the session, without signing in or updates."""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ... import bridge, session_string

if TYPE_CHECKING:
    from .. import Client


async def connect(self: Client) -> bool:
    """Open the session file and connect to Telegram. Returns whether the
    session is already signed in; :meth:`start` also signs in and starts
    handling updates.

    A ``session_string`` given to the constructor fills a new session file;
    with ``in_memory`` the session file is temporary.

    Raises:
        ConnectionError: the client is already connected.
        ValueError: ``api_id``/``api_hash`` are missing.
    """
    if self.is_connected:
        raise ConnectionError("Client is already connected")
    if not self.api_id or not self.api_hash:
        raise ValueError("api_id and api_hash are required (get yours at https://my.telegram.org)")

    self.loop = asyncio.get_running_loop()
    native = bridge.load_native()
    if self.in_memory:
        # A session that lives as long as the client: a file in a private
        # temporary directory, removed on disconnect.
        self._memory_dir = tempfile.TemporaryDirectory(prefix="oxigram-")
        directory = Path(self._memory_dir.name)
    else:
        directory = self.workdir
        directory.mkdir(parents=True, exist_ok=True)
    session_path = directory / f"{self.name}.oxigram.session"
    if self.session_string and not session_path.exists():
        _import_session_string(native, self.session_string, session_path)
    self._client = native.PyClient(
        self.api_id,
        self.api_hash,
        str(session_path),
        device_model=self.device_model,
        system_version=self.system_version,
        app_version=self.app_version,
        lang_code=self.lang_code,
        ipv6=self.ipv6,
        sleep_threshold=max(0, int(self.sleep_threshold)),
    )
    return bool(await self._call(self._require_client().is_authorized))


def _import_session_string(native: Any, text: str, session_path: Path) -> None:
    """Write the session a Pyrogram session string holds to ``session_path``."""
    session = session_string.unpack(text)
    if session.test_mode:
        raise ValueError("test-mode session strings are not supported")
    me = {"id": session.user_id, "is_bot": session.is_bot, "access_hash": None}
    native.build_session(str(session_path), session.dc_id, session.auth_key, json.dumps(me), "[]")
