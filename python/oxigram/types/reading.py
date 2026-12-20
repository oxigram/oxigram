"""Reading messages, past Pyrogram 2.0.106: `FactCheck`, `MessageReactor`,
`TranslatedText` and `TranscribedAudio`."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from ..utils import timestamp_to_datetime
from .chat import Chat
from .message_entity import MessageEntity
from .object import Object
from .service import Reaction
from .user import User

if TYPE_CHECKING:
    from ..client import Client


def _entities(
    client: Client | None, data: list[dict[str, Any]] | None
) -> list[MessageEntity] | None:
    return legacy_entities(client, [MessageEntity(**entity) for entity in data or []]) or None


class FactCheck(Object):
    """A fact check Telegram added to a channel post (``Message.fact_check``,
    :meth:`Client.get_fact_checks`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str): The fact check's text.
        entities (list[MessageEntity]): The formatting and links in the text.
            ``None`` when it has none.
        country (str): The two-letter code of the country whose users see the
            fact check. ``None`` when Telegram doesn't say.
    """

    def __init__(
        self,
        *,
        text: str,
        entities: list[MessageEntity] | None = None,
        country: str | None = None,
    ) -> None:
        self.text = text
        self.entities = entities
        self.country = country

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> FactCheck | None:
        if not data:
            return None
        return cls(
            text=data.get("text") or "",
            entities=_entities(client, data.get("entities")),
            country=data.get("country"),
        )


class MessageReactor(Object):
    """Someone who reacted to a message, and with what, as
    :meth:`Client.get_message_reactors` yields it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        user (User): The user who reacted. ``None`` when a chat did.
        chat (Chat): The channel or group that reacted, for anonymous
            reactions. ``None`` when a user did.
        reaction (Reaction): The reaction: an emoji or a custom emoji.
        date (datetime): When they reacted, in local time.
        is_big (bool): Whether the reaction played its bigger animation.
        is_unread (bool): Whether you haven't seen the reaction yet.
        is_outgoing (bool): Whether it is your own reaction.
    """

    def __init__(
        self,
        *,
        reaction: Reaction,
        user: User | None = None,
        chat: Chat | None = None,
        date: datetime | None = None,
        is_big: bool = False,
        is_unread: bool = False,
        is_outgoing: bool = False,
    ) -> None:
        self.user = user
        self.chat = chat
        self.reaction = reaction
        self.date = date
        self.is_big = is_big
        self.is_unread = is_unread
        self.is_outgoing = is_outgoing

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> MessageReactor:
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        return cls(
            user=User._parse(client, data.get("user")),
            chat=chat,
            reaction=Reaction(**data["reaction"]),
            date=timestamp_to_datetime(data.get("date")),
            is_big=bool(data.get("is_big")),
            is_unread=bool(data.get("is_unread")),
            is_outgoing=bool(data.get("is_outgoing")),
        )


class TranslatedText(Object):
    """A text Telegram translated (:meth:`Client.translate_text`,
    :meth:`Client.translate_message_text`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str): The translation.
        entities (list[MessageEntity]): The formatting of the translation.
            ``None`` when it has none.
    """

    def __init__(self, *, text: str, entities: list[MessageEntity] | None = None) -> None:
        self.text = text
        self.entities = entities

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> TranslatedText:
        return cls(text=data.get("text") or "", entities=_entities(client, data.get("entities")))


class TranscribedAudio(Object):
    """The text of a voice message or video note, as
    :meth:`Client.transcribe_audio` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        transcription_id (str): The transcription's id.
        text (str): The text heard so far.
        is_pending (bool): Whether Telegram is still transcribing: call
            :meth:`Client.transcribe_audio` again later for the whole text.
        trial_remains_num (int): For accounts without Telegram Premium, how
            many free transcriptions are left. ``None`` otherwise.
        trial_remains_until_date (datetime): For accounts without Telegram
            Premium, when the free transcriptions are renewed, in local time.
            ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        transcription_id: str,
        text: str,
        is_pending: bool = False,
        trial_remains_num: int | None = None,
        trial_remains_until_date: datetime | None = None,
    ) -> None:
        self.transcription_id = transcription_id
        self.text = text
        self.is_pending = is_pending
        self.trial_remains_num = trial_remains_num
        self.trial_remains_until_date = trial_remains_until_date

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> TranscribedAudio:
        return cls(
            transcription_id=data.get("transcription_id") or "",
            text=data.get("text") or "",
            is_pending=bool(data.get("is_pending")),
            trial_remains_num=data.get("trial_remains_num"),
            trial_remains_until_date=timestamp_to_datetime(data.get("trial_remains_until_date")),
        )
