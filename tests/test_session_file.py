"""The session file is Pyrogram's: `{name}.session` in `workdir`, read and
written in Pyrogram 2.0.106's sqlite layout (through the real native core,
no network).

`pyrogram.session` was written by real Pyrogram 2.0.106's `FileStorage`: DC
4, API id 12345, auth key bytes 0..255, signed in as bot 777, five cached
peers."""

from __future__ import annotations

import asyncio
import shutil
import sqlite3
from pathlib import Path

from oxigram import Client, session_string

FIXTURE = Path(__file__).with_name("pyrogram.session")


def _schema(path: Path) -> list[tuple[str, str, str]]:
    with sqlite3.connect(path) as db:
        rows = db.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
    return [row for row in rows if not row[1].startswith("oxigram_")]


def _session_row(path: Path) -> tuple:
    with sqlite3.connect(path) as db:
        return db.execute(
            "SELECT dc_id, api_id, test_mode, auth_key, user_id, is_bot FROM sessions"
        ).fetchone()


def _run(app: Client, body=None):
    async def main():
        authorized = await app.connect()
        try:
            return authorized, (await body() if body else None)
        finally:
            await app.disconnect()

    return asyncio.run(main())


def test_a_pyrogram_session_file_opens_signed_in(tmp_path):
    shutil.copy(FIXTURE, tmp_path / "bot.session")
    app = Client("bot", api_id=12345, api_hash="h", workdir=str(tmp_path))

    authorized, exported = _run(app, app.export_session_string)

    assert authorized is True
    assert exported == session_string.pack(
        session_string.SessionString(4, 12345, False, bytes(range(256)), 777, True)
    )
    # still Pyrogram's file: same row, same schema
    assert _session_row(tmp_path / "bot.session") == (4, 12345, 0, bytes(range(256)), 777, 1)
    assert _schema(tmp_path / "bot.session") == _schema(FIXTURE)


def test_a_new_session_file_is_pyrogram_blank(tmp_path):
    app = Client("fresh", api_id=12345, api_hash="h", workdir=str(tmp_path))

    authorized, _ = _run(app)

    path = tmp_path / "fresh.session"
    assert authorized is False
    assert sorted(p.name for p in tmp_path.iterdir()) == ["fresh.session"]
    assert _schema(path) == _schema(FIXTURE)
    assert _session_row(path) == (2, 12345, 0, None, None, None)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT number FROM version").fetchall() == [(3,)]


def test_a_session_without_an_account_starts_over(tmp_path):
    """Pyrogram makes a new auth key for a session that never signed in."""
    path = tmp_path / "half.session"
    shutil.copy(FIXTURE, path)
    with sqlite3.connect(path) as db:
        db.execute("UPDATE sessions SET user_id = NULL, is_bot = NULL")

    authorized, _ = _run(Client("half", api_id=1, api_hash="h", workdir=str(tmp_path)))

    assert authorized is False
    assert _session_row(path) == (2, 1, 0, None, None, None)


def test_an_older_pyrogram_schema_is_migrated(tmp_path):
    """Version 2 files (no `api_id`) gain the column, as Pyrogram's own
    migration does, and the client's API id fills it."""
    path = tmp_path / "old.session"
    shutil.copy(FIXTURE, path)
    with sqlite3.connect(path) as db:
        db.execute("ALTER TABLE sessions DROP COLUMN api_id")
        db.execute("UPDATE version SET number = 2")

    authorized, _ = _run(Client("old", api_id=777, api_hash="h", workdir=str(tmp_path)))

    assert authorized is True
    assert _session_row(path) == (4, 777, 0, bytes(range(256)), 777, 1)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT number FROM version").fetchall() == [(3,)]


def test_in_memory_writes_no_file(tmp_path):
    authorized, _ = _run(
        Client("mem", api_id=1, api_hash="h", workdir=str(tmp_path), in_memory=True)
    )
    assert authorized is False
    assert list(tmp_path.iterdir()) == []


def test_chat_ids_resolve_from_the_session_file(tmp_path):
    """As Pyrogram's `resolve_peer` reads its storage: a restarted client
    knows the access hashes it saved, without asking Telegram."""
    from oxigram import raw

    shutil.copy(FIXTURE, tmp_path / "bot.session")
    app = Client("bot", api_id=12345, api_hash="h", workdir=str(tmp_path))

    async def resolve():
        return [await app.resolve_peer(peer) for peer in (42, -55, -1000000001234)]

    _, peers = _run(app, resolve)

    assert [type(peer) for peer in peers] == [
        raw.types.InputPeerUser,
        raw.types.InputPeerChat,
        raw.types.InputPeerChannel,
    ]
    assert (peers[0].user_id, peers[0].access_hash) == (42, 4242)
    assert peers[1].chat_id == 55
    assert (peers[2].channel_id, peers[2].access_hash) == (1234, 1234)
