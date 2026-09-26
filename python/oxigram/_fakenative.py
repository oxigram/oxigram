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
LAYER: int = 0  # the offline fake does not implement a real TL layer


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
            "language_code": "en",
            "dc_id": 2,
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

    def stop(self, updates_only: bool = False) -> None:
        _record(method="stop", updates_only=updates_only)
        return None

    # -- messages ---------------------------------------------------------

    def send_message(
        self,
        chat_id: int,
        text: str,
        parse_mode: str = "markdown",
        reply_to_message_id: int | None = None,
        link_preview: bool = True,
        reply_markup_json: str | None = None,
    ) -> str:
        self._next_id += 1
        record: dict[str, Any] = {
            "method": "send_message",
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "reply_to_message_id": reply_to_message_id,
        }
        if reply_markup_json is not None:
            record["reply_markup"] = json.loads(reply_markup_json)
        _record(**record)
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
        link_preview: bool = True,
        reply_markup_json: str | None = None,
    ) -> str:
        record: dict[str, Any] = {
            "method": "edit_message_text",
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": parse_mode,
        }
        if reply_markup_json is not None:
            record["reply_markup"] = json.loads(reply_markup_json)
        _record(**record)
        return json.dumps(
            {
                "v": 1,
                "id": message_id,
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
                "reply_to_message_id": None,
                "media": False,
            }
        )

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

    # -- users and members --------------------------------------------------

    def get_users(self, user_ids: list[int]) -> str:
        _record(method="get_users", user_ids=user_ids)
        users = [
            {
                "v": 1,
                "id": user_id,
                "is_bot": False,
                "is_self": False,
                "first_name": f"User{user_id}",
                "last_name": None,
                "username": f"user{user_id}",
                "language_code": "en-US",
                "dc_id": 2,
            }
            for user_id in user_ids
        ]
        return json.dumps(users)

    def get_chat_member(self, chat_id: int, user_id: int) -> str:
        _record(method="get_chat_member", chat_id=chat_id, user_id=user_id)
        return json.dumps(
            {
                "v": 1,
                "status": "administrator",
                "user": {
                    "v": 1,
                    "id": user_id,
                    "is_bot": False,
                    "is_self": False,
                    "first_name": f"User{user_id}",
                    "last_name": None,
                    "username": f"user{user_id}",
                    "language_code": "en-US",
                    "dc_id": 2,
                },
                "privileges": {
                    "can_change_info": True,
                    "can_delete_messages": True,
                    "can_edit_messages": False,
                    "can_invite_users": True,
                    "can_manage_video_chats": False,
                    "can_pin_messages": True,
                    "can_post_messages": False,
                    "can_promote_members": False,
                    "can_restrict_members": True,
                    "is_anonymous": False,
                },
                "banned_rights": None,
            }
        )

    def get_chat_members_count(self, chat_id: int) -> int:
        _record(method="get_chat_members_count", chat_id=chat_id)
        return 42

    def get_chat_members(
        self,
        chat_id: int,
        filter: str | None = None,
        offset: int = 0,
        limit: int = 200,
    ) -> str:
        _record(method="get_chat_members", chat_id=chat_id, filter=filter, offset=offset)
        total = 2
        members = [
            {
                "v": 1,
                "status": "creator",
                "user": {"v": 1, "id": 1, "is_bot": False, "first_name": "Owner"},
                "privileges": {"can_change_info": True},
                "banned_rights": None,
            },
            {
                "v": 1,
                "status": "administrator",
                "user": {"v": 1, "id": 2, "is_bot": True, "first_name": "Admin"},
                "privileges": {"can_delete_messages": True, "is_anonymous": False},
                "banned_rights": None,
            },
        ]
        window = members[offset : offset + limit]
        return json.dumps({"total": total, "members": window})

    # -- admin actions ------------------------------------------------------

    def ban_chat_member(self, chat_id: int, user_id: int, until_date: int | None = None) -> None:
        _record(method="ban_chat_member", chat_id=chat_id, user_id=user_id, until_date=until_date)
        return None

    def unban_chat_member(self, chat_id: int, user_id: int) -> None:
        _record(method="unban_chat_member", chat_id=chat_id, user_id=user_id)
        return None

    def restrict_chat_member(
        self,
        chat_id: int,
        user_id: int,
        permissions_json: str,
        until_date: int | None = None,
    ) -> None:
        _record(
            method="restrict_chat_member",
            chat_id=chat_id,
            user_id=user_id,
            permissions=json.loads(permissions_json),
            until_date=until_date,
        )
        return None

    def promote_chat_member(self, chat_id: int, user_id: int, privileges_json: str) -> None:
        _record(
            method="promote_chat_member",
            chat_id=chat_id,
            user_id=user_id,
            privileges=json.loads(privileges_json),
        )
        return None

    def pin_chat_message(
        self, chat_id: int, message_id: int, both_sides: bool = False, silent: bool = False
    ) -> None:
        _record(
            method="pin_chat_message",
            chat_id=chat_id,
            message_id=message_id,
            both_sides=both_sides,
            silent=silent,
        )
        return None

    def unpin_chat_message(self, chat_id: int, message_id: int) -> None:
        _record(method="unpin_chat_message", chat_id=chat_id, message_id=message_id)
        return None

    def unpin_all_chat_messages(self, chat_id: int) -> None:
        _record(method="unpin_all_chat_messages", chat_id=chat_id)
        return None

    # -- callbacks and inline queries ----------------------------------------

    def answer_callback_query(
        self,
        query_id: int,
        text: str | None = None,
        show_alert: bool = False,
        url: str | None = None,
        cache_time: int = 0,
    ) -> None:
        _record(
            method="answer_callback_query",
            query_id=query_id,
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )
        return None

    def answer_inline_query(
        self,
        query_id: int,
        results_json: str,
        cache_time: int = 5,
        is_personal: bool = False,
        next_offset: str | None = None,
        switch_pm_text: str | None = None,
        switch_pm_param: str | None = None,
    ) -> None:
        _record(
            method="answer_inline_query",
            query_id=query_id,
            results=json.loads(results_json),
            cache_time=cache_time,
            is_personal=is_personal,
            switch_pm_text=switch_pm_text,
        )
        return None
