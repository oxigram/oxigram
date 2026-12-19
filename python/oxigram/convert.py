"""Convert Pyrogram session files into oxigram (grammers) sessions.

    python -m oxigram.convert <pyrogram.session> [<output.oxigram.session>]
    python -m oxigram.convert --inspect <session-file>   (either format)

The Pyrogram side is read here (stdlib sqlite3, schema from Pyrogram's
SQLiteStorage); the grammers side is written by the native core via the public
Session trait, so the tool never depends on grammers' internal table layout.

A converted session keeps the bot *or user* authorization of the source: the
MTProto auth key, the home DC, the self user, and the peer cache (access
hashes) are all carried over. No re-login is needed, and — notably —
converting a **user** session yields a working user account — the same
authorization interactive login would produce.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

PEER_TYPES = ("user", "bot", "group", "supergroup", "channel")

# What `Client(name)` appends to its name to find its session file.
SESSION_SUFFIX = ".oxigram.session"


class ConvertError(Exception):
    pass


def _connect_ro(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise ConvertError(f"no such file: {path}")
    # Read-only: never touch (or lock) the source session.
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _tables(conn: sqlite3.Connection) -> set:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    return {r["name"] for r in rows}


# ---------------------------------------------------------------------------
# Reading Pyrogram sessions


def read_pyrogram_session(path) -> dict:
    """Extract everything oxigram needs from a Pyrogram .session sqlite file."""
    path = Path(path)
    conn = _connect_ro(path)
    try:
        return _read_pyrogram(conn, path)
    except sqlite3.DatabaseError as e:
        raise ConvertError(f"cannot read {path}: {e}") from e
    finally:
        conn.close()


def _read_pyrogram(conn: sqlite3.Connection, path: Path) -> dict[str, Any]:
    tables = _tables(conn)
    if "sessions" not in tables or "peers" not in tables:
        raise ConvertError(
            f"{path} does not look like a Pyrogram session "
            f"(tables found: {', '.join(sorted(tables)) or 'none'})"
        )

    warnings: list[str] = []
    version_row = conn.execute("SELECT number FROM version").fetchone()
    version = version_row["number"] if version_row else None
    if version is not None and version < 3:
        warnings.append(f"old session schema (v{version}); converted anyway")

    try:
        row = conn.execute(
            "SELECT dc_id, test_mode, auth_key, user_id, is_bot FROM sessions LIMIT 1"
        ).fetchone()
    except sqlite3.OperationalError as e:
        raise ConvertError(f"cannot read sessions table: {e}") from e

    if row is None:
        raise ConvertError("sessions table is empty")
    if row["test_mode"]:
        raise ConvertError("test-mode sessions are not supported (connect to production instead)")

    auth_key = row["auth_key"]
    if not auth_key:
        raise ConvertError("the session has no auth key; sign in with Pyrogram first, then convert")
    if len(auth_key) != 256:
        raise ConvertError(f"unexpected auth key length {len(auth_key)} (expected 256 bytes)")

    user_id = row["user_id"]
    if user_id is None:
        raise ConvertError("no account is bound to this session (incomplete Pyrogram login)")

    try:
        api_id = conn.execute("SELECT api_id FROM sessions LIMIT 1").fetchone()["api_id"]
    except sqlite3.OperationalError:
        api_id = None  # schema < 3
    if not api_id:
        warnings.append("the source session does not record an api_id")

    peers = []
    self_hash = None
    try:
        rows = conn.execute("SELECT id, access_hash, type FROM peers").fetchall()
    except sqlite3.OperationalError:
        rows = []

    for peer in rows:
        marked_id = peer["id"]
        peer_type = peer["type"]
        if marked_id == user_id:  # handled separately as the self user
            if peer_type in ("user", "bot"):
                self_hash = peer["access_hash"]
            continue
        if peer_type not in PEER_TYPES:
            continue
        peers.append(
            {
                "id": marked_id,
                "access_hash": peer["access_hash"],
                "type": peer_type,
            }
        )

    return {
        "format": "pyrogram",
        "warnings": warnings,
        "path": str(path),
        "schema_version": version,
        "home_dc": row["dc_id"],
        "api_id": api_id,
        "auth_key": auth_key,
        "user_id": user_id,
        "is_bot": bool(row["is_bot"]) if row["is_bot"] is not None else None,
        "self_access_hash": self_hash,
        "peers": peers,
    }


# ---------------------------------------------------------------------------
# Reading oxigram (grammers) sessions


def read_oxigram_session(path) -> dict[str, Any]:
    """Read back an oxigram session (its layout is part of the inspect tool)."""
    path = Path(path)
    conn = _connect_ro(path)
    try:
        tables = _tables(conn)
        if "peer_info" not in tables or "dc_option" not in tables:
            raise ConvertError(
                f"{path} does not look like an oxigram session "
                f"(tables found: {', '.join(sorted(tables)) or 'none'})"
            )

        home = conn.execute("SELECT dc_id FROM dc_home").fetchall()
        dcs = [
            {
                "dc_id": r["dc_id"],
                "ipv4": r["ipv4"],
                "auth_key": len(r["auth_key"]) == 256 if r["auth_key"] else False,
            }
            for r in conn.execute("SELECT dc_id, ipv4, auth_key FROM dc_option").fetchall()
        ]

        peers = []
        for r in conn.execute("SELECT peer_id, hash, subtype FROM peer_info").fetchall():
            subtype = r["subtype"] or 0
            peers.append(
                {
                    "id": r["peer_id"],
                    "access_hash": r["hash"],
                    "is_self": bool(subtype & 1),
                    "is_bot": bool(subtype & 2),
                    "megagroup": bool(subtype & 4),
                    "broadcast": bool(subtype & 8),
                }
            )

        self_user = next((p for p in peers if p["is_self"]), None)
        state = conn.execute("SELECT pts, qts, date, seq FROM update_state").fetchone()

        return {
            "format": "oxigram",
            "path": str(path),
            "home_dc": home[0]["dc_id"] if home else None,
            "datacenters": dcs,
            "self_user": self_user,
            "peer_count": len(peers),
            "peers": peers,
            "update_state": dict(state) if state else None,
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Conversion


def convert(
    source: str | Path,
    target: str | Path | None = None,
    force: bool = False,
    native: Any = None,
) -> dict[str, Any]:
    """Convert a Pyrogram session into an oxigram session. Returns a report."""
    from . import bridge

    source = Path(source)
    data = read_pyrogram_session(source)

    if target is None:
        target = source.with_name(source.stem + SESSION_SUFFIX)
    target = Path(target)
    if target.exists() and not force:
        raise ConvertError(f"target exists: {target} (use --force to overwrite)")

    if native is None:
        native = bridge.load_native()

    # Build next to the target and swap it in only once it is complete, so a
    # failed conversion never costs the existing session.
    staging = target.with_name(target.name + ".partial")
    staging.unlink(missing_ok=True)

    self_payload = {
        "id": data["user_id"],
        "is_bot": data["is_bot"],
        "access_hash": data["self_access_hash"],
    }
    try:
        summary = json.loads(
            native.build_session(
                str(staging),
                data["home_dc"],
                data["auth_key"],
                json.dumps(self_payload),
                json.dumps(data["peers"]),
            )
        )
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)
    summary["target"] = str(target)

    warnings = list(data["warnings"])
    if data["self_access_hash"] is None:
        warnings.append(
            "the self user's access hash was not in the source peer cache; "
            "some self-targeted methods may need to re-resolve it"
        )

    report = dict(summary)
    report["warnings"] = warnings
    report["source"] = data["path"]
    report["source_api_id"] = data["api_id"]
    report["user_id"] = data["user_id"]
    report["is_bot"] = data["is_bot"]
    report["self_access_hash"] = data["self_access_hash"]
    report["verification"] = read_oxigram_session(target)
    return report


# ---------------------------------------------------------------------------
# CLI


def _print_report(report: dict[str, Any]) -> None:
    print(f"source          {report['source']}")
    print(f"target          {report['target']}")
    print(f"account         id={report['user_id']} bot={report['is_bot']}")
    print(f"home dc         {report['home_dc']} (auth key stored)")
    print(f"peers converted {report['peers_converted']} (skipped {report['peers_skipped']})")
    verification = report.get("verification") or {}
    if verification:
        self_user = verification.get("self_user")
        print(
            f"verify          self_user={self_user and self_user['id']}, "
            f"peers={verification['peer_count']}, "
            f"home_dc={verification['home_dc']}"
        )


def _usage_hint(target: Path) -> str:
    """How to open the converted session: `Client(name)` reads
    ``<workdir>/<name>.oxigram.session``."""
    if not target.name.endswith(SESSION_SUFFIX):
        return (
            f"Rename it to <name>{SESSION_SUFFIX} for Client(<name>) to find it "
            "(Client appends that suffix to its name)."
        )
    name = target.name[: -len(SESSION_SUFFIX)]
    return f'Use it with Client("{name}", api_id=..., api_hash=..., workdir="{target.parent}").'


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oxigram.convert",
        description="Convert Pyrogram sessions to oxigram sessions",
    )
    parser.add_argument("source", help="Pyrogram .session file (or --inspect target)")
    parser.add_argument(
        "target",
        nargs="?",
        help="output .oxigram.session path (default: <source stem>.oxigram.session)",
    )
    parser.add_argument("--force", action="store_true", help="overwrite existing target")
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="inspect a session file (auto-detects format) instead of converting",
    )
    args = parser.parse_args(argv)

    try:
        if args.inspect:
            try:
                data = read_oxigram_session(args.source)
            except ConvertError:
                data = read_pyrogram_session(args.source)
                data.pop("auth_key", None)  # don't dump binary
            print(json.dumps(data, indent=2, default=str))
            return 0

        report = convert(args.source, args.target, force=args.force)
        for warning in report["warnings"]:
            print(f"warning: {warning}", file=sys.stderr)
        _print_report(report)
        print(f"\nDone. {_usage_hint(Path(report['target']))}")
        return 0
    except ConvertError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
