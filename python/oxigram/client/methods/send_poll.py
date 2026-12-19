"""`Client.send_poll` — send a native poll."""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING

from ...enums import ParseMode, PollType
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_poll(
    self: Client,
    chat_id: int | str,
    question: str,
    options: Iterable[str],
    is_anonymous: bool = True,
    type: PollType = PollType.REGULAR,
    allows_multiple_answers: bool | None = None,
    correct_option_id: int | None = None,
    explanation: str | None = None,
    explanation_parse_mode: ParseMode | None = None,
    explanation_entities: list[MessageEntity] | None = None,
    open_period: int | None = None,
    close_date: datetime | None = None,
    is_closed: bool | None = None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
) -> Message:
    """Send a new poll. Returns the sent Message.

    ``type`` picks ``PollType.QUIZ`` or ``PollType.REGULAR``,
    ``is_anonymous`` inverts into the wire's ``public_voters``,
    ``correct_option_id`` is the 0-based correct answer of a quiz, and
    ``explanation`` parses with the client's parse mode
    (``explanation_entities`` overrides it).

    The option count and lengths are Telegram's to judge: invalid polls
    come back as the mapped RPC errors.
    """
    # A None explanation stays unset on the wire instead of parsing to "".
    if explanation is not None:
        solution, parsed_solution_entities = await self._parse_text_entities(
            explanation, explanation_parse_mode, explanation_entities
        )
    else:
        solution, parsed_solution_entities = None, None
    return await self._send(
        self._require_client().send_poll,
        chat_id,
        question,
        json.dumps(list(options)),
        is_anonymous,
        type == PollType.QUIZ,
        bool(allows_multiple_answers),
        correct_option_id,
        solution,
        parsed_solution_entities,
        open_period or None,
        datetime_to_timestamp(close_date),
        bool(is_closed),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup_json(reply_markup),
    )
