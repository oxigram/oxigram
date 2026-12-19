"""`Client.send_poll` — send a native poll."""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...enums import PollType
from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


def _poll_type_value(type: Any) -> str:
    """The poll type's schema value — a `PollType` member or its string."""
    value = getattr(type, "value", None) or type or PollType.REGULAR.value
    return str(value)


async def send_poll(
    self: Client,
    chat_id: int | str,
    question: str,
    options: Iterable[str],
    is_anonymous: bool = True,
    type: Any = PollType.REGULAR,
    allows_multiple_answers: bool | None = None,
    correct_option_id: int | None = None,
    explanation: str | None = None,
    explanation_parse_mode: Any | None = None,
    explanation_entities: Any | None = None,
    open_period: int | None = None,
    close_date: datetime | None = None,
    is_closed: bool | None = None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a new poll. Returns the sent Message.

    The Pyrogram contract, verbatim mapping included: ``type`` picks
    ``PollType.QUIZ`` or ``PollType.REGULAR`` (``quiz`` on the wire),
    ``is_anonymous`` inverts into the wire's ``public_voters``,
    ``correct_option_id`` is the 0-based correct answer of a quiz, and
    ``explanation`` parses with the client's parse mode like every text
    (``explanation_entities`` overrides it).

    Like Pyrogram, the option count and lengths are Telegram's to judge —
    invalid polls come back as the mapped RPC errors.
    """
    if not isinstance(question, str):
        question = str(question)
    options = [str(option) for option in options]

    # The quiz explanation parses with the Pyrogram dialect, exactly like a
    # message text or a media caption (the entities list overrides). A
    # None explanation stays unset on the wire, like Pyrogram's parse of a
    # None text.
    if explanation is not None:
        solution, solution_entities_json = await self._parse_text_entities(
            explanation, explanation_parse_mode, explanation_entities
        )
    else:
        solution, solution_entities_json = None, None
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_poll,
        resolved,
        question,
        json.dumps(options),
        bool(is_anonymous),
        _poll_type_value(type) == PollType.QUIZ.value,
        bool(allows_multiple_answers),
        int(correct_option_id) if correct_option_id is not None else None,
        solution,
        solution_entities_json,
        int(open_period) if open_period else None,
        datetime_to_timestamp(close_date),
        bool(is_closed),
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
