"""Session conversion tests: synthetic Pyrogram session -> oxigram session.

These tests use the real native module: `build_session` is a pure local
database write and needs no network.
"""

from __future__ import annotations

import sqlite3

import pytest
from oxigram import _oxigram as real_native
from oxigram.convert import (
    ConvertError,
    convert,
    read_oxigram_session,
    read_pyrogram_session,
)

SCHEMA = """
CREATE TABLE sessions
(
    dc_id     INTEGER PRIMARY KEY,
    api_id    INTEGER,
    test_mode INTEGER,
    auth_key  BLOB,
    date      INTEGER NOT NULL,
    user_id   INTEGER,
    is_bot    INTEGER
);
CREATE TABLE peers
(
    id             INTEGER PRIMARY KEY,
    access_hash    INTEGER,
    type           INTEGER NOT NULL,
    username       TEXT,
    phone_number   TEXT,
    last_updated_on INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE version
(
    number INTEGER PRIMARY KEY
);
"""

AUTH_KEY = bytes((i * 7) % 256 for i in range(256))


def make_pyrogram_session(
    path, dc_id=2, test_mode=0, auth_key=AUTH_KEY, user_id=999001, is_bot=1, api_id=12345, peers=()
):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO version VALUES (3)")
    conn.execute(
        "INSERT INTO sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
        (dc_id, api_id, test_mode, auth_key, 1700000000, user_id, is_bot),
    )
    for peer_id, access_hash, peer_type in peers:
        conn.execute(
            "INSERT INTO peers (id, access_hash, type) VALUES (?, ?, ?)",
            (peer_id, access_hash, peer_type),
        )
    conn.commit()
    conn.close()
    return path


FULL_PEERS = [
    (999001, 424242, "bot"),  # the self user, cached by Pyrogram
    (222, 555, "user"),
    (-333, 0, "group"),  # basic groups have hash 0
    (-1001234567890, 777, "supergroup"),
    (-1009876543210, 888, "channel"),
    (7, 9, "weirdtype"),  # unknown type -> skipped
]


def test_read_pyrogram_session(tmp_path):
    src = make_pyrogram_session(tmp_path / "bot.session", peers=FULL_PEERS)
    data = read_pyrogram_session(src)

    assert data["home_dc"] == 2
    assert data["user_id"] == 999001
    assert data["is_bot"] is True
    assert data["auth_key"] == AUTH_KEY
    assert data["self_access_hash"] == 424242
    assert {p["id"] for p in data["peers"]} == {222, -333, -1001234567890, -1009876543210}


def test_read_rejects_non_pyrogram_file(tmp_path):
    bogus = tmp_path / "bogus.session"
    bogus.write_text("not a database")
    with pytest.raises(ConvertError):
        read_pyrogram_session(bogus)

    empty_db = tmp_path / "empty.session"
    sqlite3.connect(empty_db).close()  # sqlite file, no tables
    with pytest.raises(ConvertError):
        read_pyrogram_session(empty_db)


def test_read_rejects_unauthorized_or_test_sessions(tmp_path):
    src = make_pyrogram_session(tmp_path / "a.session", auth_key=None)
    with pytest.raises(ConvertError):
        read_pyrogram_session(src)

    src = make_pyrogram_session(tmp_path / "b.session", user_id=None)
    with pytest.raises(ConvertError):
        read_pyrogram_session(src)

    src = make_pyrogram_session(tmp_path / "c.session", test_mode=1)
    with pytest.raises(ConvertError):
        read_pyrogram_session(src)


def test_convert_end_to_end(tmp_path):
    src = make_pyrogram_session(tmp_path / "bot.session", peers=FULL_PEERS)
    target = tmp_path / "bot.oxigram.session"

    report = convert(src, target, native=real_native)
    assert report["home_dc"] == 2
    assert report["self_user_set"] is True
    # the self row is handled separately and "weirdtype" is filtered by the reader,
    # so native sees and converts exactly the 4 well-formed peers
    assert report["peers_converted"] == 4
    assert report["peers_skipped"] == 0
    assert report["user_id"] == 999001

    # Verify by reading the grammers-format target back.
    out = read_oxigram_session(target)
    assert out["home_dc"] == 2
    assert any(dc["dc_id"] == 2 and dc["auth_key"] for dc in out["datacenters"])

    peers = {p["id"]: p for p in out["peers"]}
    assert set(peers) == {999001, 222, -333, -1001234567890, -1009876543210}

    me = peers[999001]
    assert me["is_self"] and me["is_bot"] and me["access_hash"] == 424242

    assert peers[222]["access_hash"] == 555
    assert not peers[222]["is_self"] and not peers[222]["is_bot"]

    # basic group: InputPeerChat needs no hash; grammers stores 0/None for it
    assert peers[-333]["access_hash"] in (None, 0)

    assert peers[-1001234567890]["megagroup"] and peers[-1001234567890]["access_hash"] == 777
    assert peers[-1009876543210]["broadcast"] and peers[-1009876543210]["access_hash"] == 888

    # The auth key blob must be byte-identical in the dc_option row.
    conn = sqlite3.connect(target)
    stored = conn.execute("SELECT auth_key FROM dc_option WHERE dc_id = 2").fetchone()[0]
    conn.close()
    assert bytes(stored) == AUTH_KEY


def test_convert_user_session(tmp_path):
    src = make_pyrogram_session(
        tmp_path / "user.session",
        user_id=1234,
        is_bot=0,
        peers=[(1234, 99, "user"), (222, 555, "user")],
    )
    report = convert(src, native=real_native)
    assert report["is_bot"] is False

    out = read_oxigram_session(report["target"])
    me = out["self_user"]
    assert me["id"] == 1234
    assert me["is_self"] and not me["is_bot"] and me["access_hash"] == 99


def test_convert_target_exists(tmp_path):
    src = make_pyrogram_session(tmp_path / "bot.session")
    target = tmp_path / "bot.oxigram.session"

    convert(src, target, native=real_native)
    with pytest.raises(ConvertError):
        convert(src, target, native=real_native)

    report = convert(src, target, force=True, native=real_native)
    assert report["peers_converted"] == 0  # no peers in source


def test_convert_default_target_name(tmp_path):
    src = make_pyrogram_session(tmp_path / "mybot.session")
    report = convert(src, native=real_native)
    assert report["target"].endswith("mybot.oxigram.session")


def test_a_failed_forced_conversion_keeps_the_existing_target(tmp_path):
    src = make_pyrogram_session(tmp_path / "bot.session")
    target = tmp_path / "bot.oxigram.session"
    convert(src, target, native=real_native)
    before = target.read_bytes()

    class Broken:
        def build_session(self, *args):
            raise RuntimeError("disk full")

    with pytest.raises(RuntimeError):
        convert(src, target, force=True, native=Broken())
    assert target.read_bytes() == before
    assert not (tmp_path / "bot.oxigram.session.partial").exists()


def test_the_cli_hint_names_the_client_that_opens_the_session(tmp_path, capsys):
    from oxigram.convert import main

    src = make_pyrogram_session(tmp_path / "mybot.session")
    assert main([str(src)]) == 0
    out = capsys.readouterr().out
    assert 'Client("mybot"' in out
    assert f'workdir="{tmp_path}"' in out


def test_peers_whose_type_contradicts_their_id_are_skipped(tmp_path):
    src = make_pyrogram_session(
        tmp_path / "bot.session",
        peers=[
            (42, 7, "user"),
            (-1001234567890, 8, "user"),  # a channel id claiming to be a user
            (-4321, None, "group"),
        ],
    )
    report = convert(src, native=real_native)
    assert (report["peers_converted"], report["peers_skipped"]) == (2, 1)
