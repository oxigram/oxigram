"""Poll message media (see DESIGN.md §4.3).

Pyrogram's poll types — built from the native schema dicts. The poll's own
lifetime (voting, state updates) stays Telegram's; the fields here are the
ones Pyrogram's ``Poll._parse`` sets, layer-227 shapes flattened to
Pyrogram's (the question and answer texts are ``TextWithEntities`` on the
wire, plain strings in Pyrogram's type).
"""

from __future__ import annotations

import base64
import contextlib
from datetime import datetime
from typing import Any

from ..enums import PollType
from .message_entity import MessageEntity


class PollOption:
    """One answer option of a poll.

    ``data`` is the option's raw payload bytes (the 0-based index a poll is
    created with); the native core ships them URL-safe base64-encoded.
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

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> PollOption | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "voter_count": self.voter_count,
            "data": base64.urlsafe_b64encode(self.data).decode().rstrip("=") if self.data else None,
        }

    def __repr__(self) -> str:
        return f"PollOption(text={self.text!r}, voter_count={self.voter_count!r})"


class Poll:
    """A native Telegram poll (Pyrogram-compatible subset).

    ``id`` is a string, like the Bot API's (and Pyrogram's) poll ids.
    ``chosen_option_id``/``correct_option_id`` are 0-based option indices,
    ``None`` until you vote and until the quiz is answered respectively.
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

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Poll | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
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
            "close_date": int(self.close_date.timestamp()) if self.close_date else None,
        }

    def __repr__(self) -> str:
        return f"Poll(id={self.id!r}, question={self.question!r})"


__all__ = ["Poll", "PollOption"]
