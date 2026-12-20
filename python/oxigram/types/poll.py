"""Poll message media, and `InputPollOption`, an option of a poll to send."""

# The question and answer texts are ``TextWithEntities`` on the wire; the
# core flattens them to plain strings, as Pyrogram's type has them, and
# hands their entities apart (``question_entities``, ``text_entities``).

from __future__ import annotations

import base64
import contextlib
from datetime import datetime
from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from ..enums import PollType
from ..utils import datetime_to_timestamp, timestamp_to_datetime
from ._from_dict import FromDict
from .chat import Chat
from .message_entity import MessageEntity
from .object import Object
from .poll_media import PollMedia
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode
    from .input_media import InputMedia
    from .message import Message


def _entities(data: list[dict[str, Any]] | None) -> list[MessageEntity] | None:
    return [MessageEntity(**entity) for entity in data] if data else None


def _entities_json(entities: list[MessageEntity] | None) -> list[dict[str, Any]] | None:
    return [entity.json() for entity in entities] if entities else None


class InputPollOption(Object):
    """An answer option of a poll to send with :meth:`Client.send_poll`, with
    formatting.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str): The option's text, 1-100 characters.
        text_parse_mode (ParseMode): How to parse ``text``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it. Only custom emoji
            formatting is kept.
        text_entities (list[MessageEntity]): Formatting entities to send with
            ``text``, instead of parsing it. ``text`` is then sent verbatim.
        media (InputMedia): Media to attach to the option: an
            :class:`~oxigram.types.InputMediaAnimation`,
            :class:`~oxigram.types.InputMediaLink`,
            :class:`~oxigram.types.InputMediaLivePhoto`,
            :class:`~oxigram.types.InputMediaLocation`,
            :class:`~oxigram.types.InputMediaPhoto`,
            :class:`~oxigram.types.InputMediaSticker`,
            :class:`~oxigram.types.InputMediaVenue` or
            :class:`~oxigram.types.InputMediaVideo`; its caption is ignored.
            Once an option has media, Telegram numbers the options itself, so
            their :attr:`~oxigram.types.PollOption.data` isn't their index.
    """

    def __init__(
        self,
        text: str,
        text_parse_mode: ParseMode | None = None,
        text_entities: list[MessageEntity] | None = None,
        media: InputMedia | None = None,
    ) -> None:
        self.text = text
        self.text_parse_mode = text_parse_mode
        self.text_entities = text_entities
        self.media = media


class PollOption(FromDict):
    """One answer option of a poll.

    Attributes:
        text (str): The option's text. Empty in poll updates that carry only
            the new vote counts.
        voter_count (int): How many users chose the option.
        data (bytes): The option's raw identifier bytes; for polls sent with
            :meth:`Client.send_poll`, the option's 0-based index. A string
            passed in is decoded from URL-safe base64.
        text_entities (list[MessageEntity]): The formatting of ``text``.
            ``None`` without any. New in oxigram, past Pyrogram 2.0.106.
        persistent_id (str): The option's identifier, which stays the same as
            options are added or deleted: ``data`` as URL-safe base64 without
            padding. Also what ``Message.reply_to_poll_option_id`` holds. New
            in oxigram, past Pyrogram 2.0.106.
        added_by_user (User): The user who added the option to the poll after
            it was sent. ``None`` otherwise. New in oxigram, past Pyrogram
            2.0.106.
        added_by_chat (Chat): The chat that added the option to the poll after
            it was sent. ``None`` otherwise. New in oxigram, past Pyrogram
            2.0.106.
        addition_date (datetime): When the option was added, in local time.
            ``None`` for the poll's original options. New in oxigram, past
            Pyrogram 2.0.106.
        media (PollMedia): The media attached to the option. ``None`` without
            any. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        text: str | None = None,
        voter_count: int = 0,
        data: bytes | str | None = None,
        text_entities: list[dict[str, Any]] | None = None,
        persistent_id: str | None = None,
        added_by_user: dict[str, Any] | None = None,
        added_by_chat: dict[str, Any] | None = None,
        addition_date: int | None = None,
        media: dict[str, Any] | None = None,
        **_extra: Any,
    ) -> None:
        self.text = text
        self.voter_count = int(voter_count or 0)
        if isinstance(data, str):
            data = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
        self.data: bytes | None = data
        self.text_entities = _entities(text_entities)
        self.persistent_id = persistent_id
        self.added_by_user = User._from_dict(added_by_user)
        self.added_by_chat = Chat._from_dict(added_by_chat)
        self.addition_date = timestamp_to_datetime(addition_date)
        self.media = PollMedia._from_dict(media)

    def json(self) -> dict[str, Any]:
        """This option as a plain dict.

        Returns:
            A dict with ``text``, ``voter_count`` and ``data`` (URL-safe
            base64 without padding, or ``None``), then the attributes past
            Pyrogram 2.0.106 that are set: entities and the adder as dicts,
            and ``addition_date`` as a unix time.
        """
        out: dict[str, Any] = {
            "text": self.text,
            "voter_count": self.voter_count,
            "data": base64.urlsafe_b64encode(self.data).decode().rstrip("=") if self.data else None,
        }
        extra = {
            "text_entities": _entities_json(self.text_entities),
            "persistent_id": self.persistent_id,
            "added_by_user": self.added_by_user.json() if self.added_by_user else None,
            "added_by_chat": self.added_by_chat.json() if self.added_by_chat else None,
            "addition_date": datetime_to_timestamp(self.addition_date),
            "media": self.media.json() if self.media else None,
        }
        out.update((key, value) for key, value in extra.items() if value is not None)
        return out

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
        correct_option_id (int): The 0-based index of a quiz's correct option
            (the last, for a quiz with several, as in Pyrogram;
            ``correct_option_ids`` lists them all). ``None`` until the quiz is
            answered.
        explanation (str): The explanation a quiz shows with its answer.
        explanation_entities (list[MessageEntity]): The formatting of
            ``explanation``.
        open_period (int): How many seconds the poll stays open after it is
            created.
        close_date (datetime): When the poll closes on its own.
        question_entities (list[MessageEntity]): The formatting of
            ``question``. ``None`` without any. New in oxigram, past Pyrogram
            2.0.106.
        description (str): The text sent with the poll (the poll message's
            ``caption``). ``None`` without one, and outside messages. New in
            oxigram, past Pyrogram 2.0.106.
        description_entities (list[MessageEntity]): The formatting of
            ``description``. ``None`` without any. New in oxigram, past
            Pyrogram 2.0.106.
        correct_option_ids (list[int]): The 0-based indexes of a quiz's
            correct options. ``None`` until the quiz is answered. New in
            oxigram, past Pyrogram 2.0.106.
        allows_revoting (bool): Whether voters may change their vote. New in
            oxigram, past Pyrogram 2.0.106.
        members_only (bool): Whether only members of the chat the poll is in
            may vote. New in oxigram, past Pyrogram 2.0.106.
        country_codes (list[str]): The countries (ISO 3166-1 alpha-2 codes)
            whose users may vote. ``None`` for every country. New in oxigram,
            past Pyrogram 2.0.106.
        hide_results_until_closes (bool): Whether the results stay hidden
            until the poll closes. New in oxigram, past Pyrogram 2.0.106.
        shuffle_options (bool): Whether each voter sees the options in a
            random order. New in oxigram, past Pyrogram 2.0.106.
        media (PollMedia): The media attached to the poll's description.
            ``None`` without any, and outside messages. New in oxigram, past
            Pyrogram 2.0.106.
        explanation_media (PollMedia): The media attached to a quiz's
            explanation. ``None`` without any. New in oxigram, past Pyrogram
            2.0.106.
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
        question_entities: list[dict[str, Any]] | None = None,
        description: str | None = None,
        description_entities: list[dict[str, Any]] | None = None,
        correct_option_ids: list[int] | None = None,
        allows_revoting: bool | None = None,
        members_only: bool | None = None,
        country_codes: list[str] | None = None,
        hide_results_until_closes: bool | None = None,
        shuffle_options: bool | None = None,
        media: dict[str, Any] | None = None,
        explanation_media: dict[str, Any] | None = None,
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
        self.question_entities = _entities(question_entities)
        self.description = description
        self.description_entities = _entities(description_entities)
        self.correct_option_ids = correct_option_ids
        self.allows_revoting = allows_revoting
        self.members_only = members_only
        self.country_codes = country_codes
        self.hide_results_until_closes = hide_results_until_closes
        self.shuffle_options = shuffle_options
        self.media = PollMedia._from_dict(media)
        self.explanation_media = PollMedia._from_dict(explanation_media)

    def json(self) -> dict[str, Any]:
        """This poll as a plain dict.

        Returns:
            A dict with every attribute Pyrogram 2.0.106's poll has: options
            and entities as dicts, ``type`` as its string value and
            ``close_date`` as a unix time; then the later ones that are set.
        """
        out: dict[str, Any] = {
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
        extra = {
            "question_entities": _entities_json(self.question_entities),
            "description": self.description,
            "description_entities": _entities_json(self.description_entities),
            "correct_option_ids": self.correct_option_ids,
            "allows_revoting": self.allows_revoting,
            "members_only": self.members_only,
            "country_codes": self.country_codes,
            "hide_results_until_closes": self.hide_results_until_closes,
            "shuffle_options": self.shuffle_options,
            "media": self.media.json() if self.media else None,
            "explanation_media": self.explanation_media.json() if self.explanation_media else None,
        }
        out.update((key, value) for key, value in extra.items() if value is not None)
        return out

    def __repr__(self) -> str:
        return f"Poll(id={self.id!r}, question={self.question!r})"


class PollOptionAdded(Object):
    """The service message of an option added to a poll
    (``Message.poll_option_added``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        poll_message (Message): The poll's message, when the service message
            is received and it still exists. ``None`` otherwise.
        option_persistent_id (str): The added option's
            :attr:`~oxigram.types.PollOption.persistent_id`.
        option_text (str): The added option's text.
        option_text_entities (list[MessageEntity]): The formatting of
            ``option_text``. ``None`` without any.
    """

    def __init__(
        self,
        *,
        poll_message: Message | None = None,
        option_persistent_id: str | None = None,
        option_text: str,
        option_text_entities: list[MessageEntity] | None = None,
    ) -> None:
        self.poll_message = poll_message
        self.option_persistent_id = option_persistent_id
        self.option_text = option_text
        self.option_text_entities = option_text_entities

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> PollOptionAdded:
        return cls(
            option_persistent_id=data.get("option_persistent_id"),
            option_text=data.get("option_text") or "",
            option_text_entities=legacy_entities(
                client, _entities(data.get("option_text_entities"))
            ),
        )


class PollOptionDeleted(PollOptionAdded):
    """The service message of an option deleted from a poll
    (``Message.poll_option_deleted``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        poll_message (Message): The poll's message, when the service message
            is received and it still exists. ``None`` otherwise.
        option_persistent_id (str): The deleted option's
            :attr:`~oxigram.types.PollOption.persistent_id`.
        option_text (str): The deleted option's text.
        option_text_entities (list[MessageEntity]): The formatting of
            ``option_text``. ``None`` without any.
    """


class PollAnswer(Update):
    """A user changed their answer in a non-anonymous poll. Bots get the
    votes in the polls they sent.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        poll_id (str): The poll's unique id (``Poll.id``).
        user (User): The user who voted. ``None`` when an anonymous admin
            voted for a chat.
        voter_chat (Chat): The chat that voted, when an anonymous admin did.
            ``None`` otherwise.
        option_ids (list[int]): The 0-based positions of the chosen options;
            empty when the vote was retracted.
        option_persistent_ids (list[str]): The persistent ids of the chosen
            options (``PollOption.persistent_id``); empty when the vote was
            retracted.
    """

    def __init__(
        self,
        *,
        poll_id: str,
        user: User | None = None,
        voter_chat: Chat | None = None,
        option_ids: list[int] | None = None,
        option_persistent_ids: list[str] | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.poll_id = poll_id
        self.user = user
        self.voter_chat = voter_chat
        self.option_ids = option_ids or []
        self.option_persistent_ids = option_persistent_ids or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> PollAnswer:
        voter_chat = Chat._from_dict(data.get("voter_chat"))
        if voter_chat is not None and client is not None:
            voter_chat._bind(client)
        return cls(
            poll_id=data["poll_id"],
            user=User._parse(client, data.get("user")),
            voter_chat=voter_chat,
            option_ids=list(data.get("option_ids") or []),
            option_persistent_ids=list(data.get("option_persistent_ids") or []),
            client=client,
        )


__all__ = ["Poll", "PollAnswer", "PollOption", "PollOptionAdded", "PollOptionDeleted"]
