"""Poll message media."""

# The question and answer texts are ``TextWithEntities`` on the wire; the
# core flattens them to plain strings, as Pyrogram's type has them.

from __future__ import annotations

import base64
import contextlib
from datetime import datetime
from typing import Any

from ..enums import PollType
from ..utils import datetime_to_timestamp
from ._from_dict import FromDict
from .message_entity import MessageEntity


class PollOption(FromDict):
    """One answer option of a poll.

    Attributes:
        text (str): The option's text. Empty in poll updates that carry only
            the new vote counts.
        voter_count (int): How many users chose the option.
        data (bytes): The option's raw identifier bytes; for polls sent with
            :meth:`Client.send_poll`, the option's 0-based index. A string
            passed in is decoded from URL-safe base64.
    """

    def __init__(
        self,
        *,
        text: str | None = None,
        voter_count: int = 0,
        data: bytes | str | None = None,
        **_extra: Any,
    ) -> None:
        self.text = text
        self.voter_count = int(voter_count or 0)
        if isinstance(data, str):
            data = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
        self.data: bytes | None = data

    def json(self) -> dict[str, Any]:
        """This option as a plain dict.

        Returns:
            A dict with ``text``, ``voter_count`` and ``data`` (URL-safe
            base64 without padding, or ``None``).
        """
        return {
            "text": self.text,
            "voter_count": self.voter_count,
            "data": base64.urlsafe_b64encode(self.data).decode().rstrip("=") if self.data else None,
        }

    def __repr__(self) -> str:
        return f"PollOption(text={self.text!r}, voter_count={self.voter_count!r})"


class Poll(FromDict):
    """A poll or quiz (``Message.poll``), or its new state in a poll update.

    Poll updates (``@app.on_poll()``) that carry only the new vote counts
    leave ``question`` and the options' texts empty.

    Attributes:
        id (str): The poll's id, a string as in Pyrogram.
        question (str): The poll's question.
        options (list[PollOption]): The answer options, in order.
        total_voter_count (int): How many users voted.
        is_closed (bool): Whether the poll is closed to new votes.
        is_anonymous (bool): Whether the voters are hidden.
        type (PollType): A regular poll or a quiz. A type oxigram doesn't
            know stays a string.
        allows_multiple_answers (bool): Whether voters may choose several
            options.
        chosen_option_id (int): The 0-based index of the option the account
            chose. ``None`` until it votes.
        correct_option_id (int): The 0-based index of a quiz's correct option.
            ``None`` until the quiz is answered.
        explanation (str): The explanation a quiz shows with its answer.
        explanation_entities (list[MessageEntity]): The formatting of
            ``explanation``.
        open_period (int): How many seconds the poll stays open after it is
            created.
        close_date (datetime): When the poll closes on its own.
    """

    def __init__(
        self,
        *,
        id: str | None = None,
        question: str | None = None,
        options: list[dict[str, Any]] | None = None,
        total_voter_count: int = 0,
        is_closed: bool | None = None,
        is_anonymous: bool | None = None,
        type: str | None = None,
        allows_multiple_answers: bool | None = None,
        chosen_option_id: int | None = None,
        correct_option_id: int | None = None,
        explanation: str | None = None,
        explanation_entities: list[dict[str, Any]] | None = None,
        open_period: int | None = None,
        close_date: int | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.question = question
        self.options: list[PollOption] | None = (
            [PollOption(**option) for option in options] if options else None
        )
        self.total_voter_count = int(total_voter_count or 0)
        self.is_closed = bool(is_closed)
        self.is_anonymous = bool(is_anonymous)
        # "quiz"/"regular", a `PollType` value like every enum field
        if isinstance(type, str):
            with contextlib.suppress(ValueError):
                type = PollType(type)
        self.type = type
        self.allows_multiple_answers = bool(allows_multiple_answers)
        self.chosen_option_id = chosen_option_id
        self.correct_option_id = correct_option_id
        self.explanation = explanation
        self.explanation_entities: list[MessageEntity] | None = (
            [MessageEntity(**entity) for entity in explanation_entities]
            if explanation_entities
            else None
        )
        self.open_period = open_period
        self.close_date = datetime.fromtimestamp(close_date) if close_date else None

    def json(self) -> dict[str, Any]:
        """This poll as a plain dict.

        Returns:
            A dict with every attribute: options and entities as dicts,
            ``type`` as its string value and ``close_date`` as a unix time.
        """
        return {
            "id": self.id,
            "question": self.question,
            "options": [option.json() for option in self.options] if self.options else None,
            "total_voter_count": self.total_voter_count,
            "is_closed": self.is_closed,
            "is_anonymous": self.is_anonymous,
            "type": getattr(self.type, "value", self.type),
            "allows_multiple_answers": self.allows_multiple_answers,
            "chosen_option_id": self.chosen_option_id,
            "correct_option_id": self.correct_option_id,
            "explanation": self.explanation,
            "explanation_entities": [entity.json() for entity in self.explanation_entities]
            if self.explanation_entities
            else None,
            "open_period": self.open_period,
            "close_date": datetime_to_timestamp(self.close_date),
        }

    def __repr__(self) -> str:
        return f"Poll(id={self.id!r}, question={self.question!r})"


__all__ = ["Poll", "PollOption"]
