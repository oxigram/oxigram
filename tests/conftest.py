"""Shared helpers for the unit tests.

The unit tests exercise the pure-Python compat logic (dispatcher, filters,
types, shims) with hand-built schema envelopes. Everything that needs
MTProto runs against Telegram's own servers in ``test_live_telegram.py``.
"""

from __future__ import annotations

import inspect
import json


def envelope(
    text,
    chat_id=111,
    chat_type="private",
    message_id=1,
    sender_id=222,
    update_type="new_message",
    **overrides,
):
    """Build a schema envelope the way the native core would emit one."""
    message = {
        "v": 1,
        "id": message_id,
        "text": text,
        "caption": None,
        "date": 1750000000,
        "outgoing": False,
        "service": None,
        "chat": {
            "v": 1,
            "id": chat_id,
            "type": chat_type,
            "title": "Test Chat" if chat_type not in ("private", "bot") else None,
            "username": "test_chat",
            "first_name": "Alice" if chat_type in ("private", "bot") else None,
            "last_name": None,
        },
        "from_user": {
            "v": 1,
            "id": sender_id,
            "is_bot": False,
            "is_self": False,
            "first_name": "Alice",
            "last_name": None,
            "username": "alice",
        },
        "sender_chat": None,
        "reply_to_message_id": None,
        "media": False,
    }
    message.update(overrides)
    return {"v": 1, "type": update_type, "message": message}


class NativeCall:
    """One recorded native call: its method name and every parameter by
    name, defaults applied (``call["chat_id"]``, ``call.args``)."""

    def __init__(self, name: str, args: dict) -> None:
        self.name = name
        self.args = args

    def __getitem__(self, param: str):
        return self.args[param]

    @property
    def options(self) -> dict:
        """The call's ``send_options``, parsed (``{}`` for a plain send)."""
        payload = self.args.get("send_options")
        return json.loads(payload) if payload else {}

    def __repr__(self) -> str:
        return f"NativeCall({self.name!r}, {self.args!r})"


def _native_signature(method) -> inspect.Signature:
    """``inspect.signature`` of a native method. CPython parses a builtin's
    ``__text_signature__`` as ASCII only, so a non-ASCII default (send_dice's
    "🎲") makes it raise; those fall back to compiling the signature text as
    a plain ``def``."""
    try:
        return inspect.signature(method)
    except UnicodeEncodeError:
        text = method.__text_signature__.replace("$self", "self, /", 1)
        namespace: dict = {}
        exec(f"def stub{text}: pass", namespace)
        return inspect.signature(namespace["stub"])


class NativeRecorder:
    """Stands in for the native ``PyClient``: every call is bound against the
    real method's signature, so a wrong arity, an unknown keyword or a
    method the core lacks fails the test instead of passing silently.

    ``replies`` maps a method name to its canned return value, or to a
    callable taking the bound arguments; ``default`` answers the rest.
    """

    def __init__(self, replies: dict | None = None, default=None) -> None:
        self.calls: list[NativeCall] = []
        self.replies = dict(replies or {})
        self.default = default

    def __getattr__(self, name: str):
        from oxigram._oxigram import PyClient

        if name.startswith("_"):
            raise AttributeError(name)
        signature = _native_signature(getattr(PyClient, name))

        async def call(*args, **kwargs):
            bound = signature.bind(None, *args, **kwargs)
            bound.apply_defaults()
            params = dict(bound.arguments)
            params.pop("self")
            self.calls.append(NativeCall(name, params))
            reply = self.replies.get(name, self.default)
            return reply(params) if callable(reply) else reply

        return call

    def last(self, name: str) -> NativeCall:
        """The most recent call of ``name``."""
        return next(call for call in reversed(self.calls) if call.name == name)
