"""Offline double of the native core (DESIGN.md §8).

``OXIGRAM_FAKE_NATIVE=<script.jsonl>`` makes :mod:`oxigram.bridge` load this
module instead of the compiled extension. It implements the exact native
contract (same methods, same JSON schema): updates are replayed from a JSONL
script, and every outbound call is recorded (and printed as JSON lines) so the
whole stack — client, dispatcher, filters, handlers, bound methods — runs for
real without talking to Telegram.
"""

from __future__ import annotations

import json
import re
import sys
from collections import deque
from typing import Any

CORE_VERSION: str = "fake"
SCHEMA_VERSION: int = 1


class OxigramError(Exception):
    pass


SENT: list[dict[str, Any]] = []  # every outbound call, in order
_script: deque[dict[str, Any]] = deque()  # pending scripted update envelopes


def configure(path: str) -> None:
    """Load the JSONL script (one update envelope per line)."""
    global _script
    _script = deque()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("//"):
                    _script.append(json.loads(line))
    except FileNotFoundError:
        pass


def _record(**record: Any) -> None:
    SENT.append(record)
    print(json.dumps(record), file=sys.stdout, flush=True)


def reset() -> None:
    SENT.clear()


# -- pure functions ----------------------------------------------------------


def parse_command(
    text: str,
    prefixes: list[str],
    commands: list[str],
    username: str,
    case_sensitive: bool,
) -> tuple[str, list[str]] | None:
    """Offline mirror of the native ``parse_command`` (DESIGN.md §4.2).

    This is the reference implementation: the same re-based logic
    Pyrogram 2.0.106 uses, which the Rust core reimplements literally.
    The shared golden corpus ``tests/parse_command.jsonl`` (checked by
    both ``cargo test`` and ``tests/test_native_parse.py``) keeps the
    two engines in lockstep.
    """
    command_re = re.compile(r"([\"'])(.*?)(?<!\\)\1|(\S+)")

    for prefix in prefixes:
        if not text.startswith(prefix):
            continue
        without_prefix = text[len(prefix) :]

        for cmd in commands:
            flags = 0 if case_sensitive else re.IGNORECASE
            if not re.match(
                rf"^(?:{cmd}(?:@?{username})?)(?:\s|$)",
                without_prefix,
                flags=flags,
            ):
                continue

            without_command = re.sub(
                rf"{cmd}(?:@?{username})?\s?",
                "",
                without_prefix,
                count=1,
                flags=flags,
            )

            args = [
                re.sub(r"\\([\"'])", r"\1", m.group(2) or m.group(3) or "")
                for m in command_re.finditer(without_command)
            ]
            return (cmd, args)

    return None


class PyClient:
    def __init__(self, api_id: int, api_hash: str, session_path: str) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_path = session_path
        self._authorized = False
        self._next_id = 1000
        self._me: dict[str, Any] = {
            "v": 1,
            "id": 999001,
            "is_bot": True,
            "is_self": True,
            "first_name": "Oxigram",
            "last_name": None,
            "username": "oxigram_test_bot",
        }

    # -- lifecycle -------------------------------------------------------

    def is_authorized(self) -> bool:
        return self._authorized

    def sign_in_bot(self, token: str) -> str | None:
        if not isinstance(token, str) or ":" not in token or not token.split(":", 1)[0].isdigit():
            raise OxigramError(
                json.dumps(
                    {
                        "kind": "rpc",
                        "message": "Telegram says: [401 AUTH_KEY_UNREGISTERED]",
                        "code": 401,
                        "name": "AUTH_KEY_UNREGISTERED",
                        "value": None,
                    }
                )
            )
        self._authorized = True
        _record(method="sign_in_bot")
        return json.dumps(self._me)

    def start_updates(self, catch_up: bool) -> None:
        _record(method="start_updates", catch_up=catch_up)
        return None

    def next_update(self) -> str | None:
        if not _script:
            return None  # exhausted: the dispatcher drains and stops
        return json.dumps(_script.popleft())

    def get_me(self) -> str:
        return json.dumps(self._me)

    def stop(self) -> None:
        _record(method="stop")
        return None

    # -- messages ---------------------------------------------------------

    def send_message(
        self,
        chat_id: int,
        text: str,
        parse_mode: str = "markdown",
        reply_to_message_id: int | None = None,
        link_preview: bool = True,
    ) -> str:
        self._next_id += 1
        _record(
            method="send_message",
            chat_id=chat_id,
            text=text,
            parse_mode=parse_mode,
            reply_to_message_id=reply_to_message_id,
        )
        return json.dumps(
            {
                "v": 1,
                "id": self._next_id,
                "text": text,
                "caption": None,
                "date": 0,
                "outgoing": True,
                "service": False,
                "chat": {
                    "v": 1,
                    "id": chat_id,
                    "type": "private",
                    "title": None,
                    "username": None,
                    "first_name": None,
                    "last_name": None,
                },
                "from_user": None,
                "sender_chat": None,
                "reply_to_message_id": reply_to_message_id,
                "media": False,
            }
        )

    def edit_message_text(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        parse_mode: str = "markdown",
    ) -> None:
        _record(
            method="edit_message_text",
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            parse_mode=parse_mode,
        )
        return None

    def delete_messages(self, chat_id: int, message_ids: list[int]) -> int:
        _record(method="delete_messages", chat_id=chat_id, message_ids=message_ids)
        return len(message_ids)

    def resolve_username(self, username: str) -> str | None:
        _record(method="resolve_username", username=username)
        return json.dumps(
            {
                "v": 1,
                "id": hash(username) % 100000,
                "type": "channel",
                "title": f"@{username}",
                "username": username,
                "first_name": None,
                "last_name": None,
            }
        )
