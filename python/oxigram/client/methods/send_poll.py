"""`Client.send_poll` — send a native poll."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode, PollType
from ...types import InputMedia, InputPollOption, Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


# The media kinds a poll and a quiz explanation (the Bot API's
# `InputPollMedia`), and an option (`InputPollOptionMedia`), can hold.
_POLL_MEDIA = frozenset(
    {"animation", "audio", "document", "live_photo", "location", "photo", "venue", "video"}
)
_OPTION_MEDIA = frozenset(
    {"animation", "link", "live_photo", "location", "photo", "sticker", "venue", "video"}
)
# kinds sent as they are, with no file
_PLACE_KINDS = frozenset({"location", "venue", "link"})


async def send_poll(
    self: Client,
    chat_id: int | str,
    question: str,
    options: Iterable[str | InputPollOption],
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
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    question_parse_mode: ParseMode | None = None,
    question_entities: list[MessageEntity] | None = None,
    correct_option_ids: list[int] | None = None,
    allows_revoting: bool | None = None,
    shuffle_options: bool | None = None,
    allow_adding_options: bool | None = None,
    hide_results_until_closes: bool | None = None,
    description: str | None = None,
    description_parse_mode: ParseMode | None = None,
    description_entities: list[MessageEntity] | None = None,
    members_only: bool | None = None,
    country_codes: list[str] | None = None,
    media: InputMedia | None = None,
    explanation_media: InputMedia | None = None,
) -> Message:
    """Send a poll, or a quiz with one or more correct answers.

    Telegram checks the poll itself (how many options, how long each one
    is): an invalid poll raises the error Telegram replies with. The question
    is sent as plain text, as in Pyrogram, unless ``question_parse_mode`` or
    ``question_entities`` is given.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        question: The poll's question.
        options: The answer options, in order: plain strings, or
            :class:`~oxigram.types.InputPollOption` objects for options with
            formatting (new in oxigram, past Pyrogram 2.0.106).
        is_anonymous: Hide who voted for what. Turn it off to make votes
            visible.
        type: :attr:`~oxigram.enums.PollType.REGULAR` for a poll,
            :attr:`~oxigram.enums.PollType.QUIZ` for a quiz with one correct
            answer.
        allows_multiple_answers: Let voters pick more than one option.
        correct_option_id: The position of the correct answer in ``options``,
            counting from 0. Required for a quiz.
        explanation: Text shown to the quiz's voters to explain the correct
            answer.
        explanation_parse_mode: How to parse ``explanation``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        explanation_entities: Formatting entities to send with
            ``explanation``, instead of parsing it. ``explanation`` is then
            sent verbatim.
        open_period: How long the poll stays open after it's sent, in seconds.
        close_date: When the poll closes.
        is_closed: Send the poll already closed.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        protect_content: Keep the message from being forwarded or saved.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        business_connection_id: The id of the business connection to send the message
            through, on behalf of the business account it connects; bots only. A
            business message's :attr:`~oxigram.types.Message.business_connection_id`
            names it.
        allow_paid_broadcast: Pay to send the message past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the message, in a
            chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to send
            to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.
        question_parse_mode: How to parse ``question``. Left out (and without
            ``question_entities``), the question is sent as plain text. Only
            custom emoji formatting is kept. New in oxigram, past Pyrogram
            2.0.106.
        question_entities: Formatting entities to send with ``question``,
            instead of parsing it. New in oxigram, past Pyrogram 2.0.106.
        correct_option_ids: The positions of every correct answer of a quiz in
            ``options``, counting from 0, for a quiz with more than one; in
            place of ``correct_option_id``. New in oxigram, past Pyrogram
            2.0.106.
        allows_revoting: Let voters change their answer. Telegram decides when
            left out: yes for polls, no for quizzes. New in oxigram, past
            Pyrogram 2.0.106.
        shuffle_options: Show the options to each voter in a random order. New
            in oxigram, past Pyrogram 2.0.106.
        allow_adding_options: Let voters add options of their own. New in
            oxigram, past Pyrogram 2.0.106.
        hide_results_until_closes: Hide the results until the poll closes. New
            in oxigram, past Pyrogram 2.0.106.
        description: A text sent with the poll, below it; 0-1024 characters
            (:attr:`~oxigram.types.Poll.description`). New in oxigram, past
            Pyrogram 2.0.106.
        description_parse_mode: How to parse ``description``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it. New in oxigram, past
            Pyrogram 2.0.106.
        description_entities: Formatting entities to send with
            ``description``, instead of parsing it. ``description`` is then
            sent verbatim. New in oxigram, past Pyrogram 2.0.106.
        members_only: Only members of the channel, for more than a day, can
            vote; in channels only. New in oxigram, past Pyrogram 2.0.106.
        country_codes: The two-letter ISO 3166-1 alpha-2 codes of the
            countries whose users can vote; every country's if left out. New
            in oxigram, past Pyrogram 2.0.106.
        media: Media to attach to the poll's description
            (:attr:`~oxigram.types.Poll.media`): an
            :class:`~oxigram.types.InputMediaAnimation`,
            :class:`~oxigram.types.InputMediaAudio`,
            :class:`~oxigram.types.InputMediaDocument`,
            :class:`~oxigram.types.InputMediaLivePhoto`,
            :class:`~oxigram.types.InputMediaLocation`,
            :class:`~oxigram.types.InputMediaPhoto`,
            :class:`~oxigram.types.InputMediaVenue` or
            :class:`~oxigram.types.InputMediaVideo`; its caption is ignored.
            Options take media of their own
            (:attr:`~oxigram.types.InputPollOption.media`). New in oxigram,
            past Pyrogram 2.0.106.
        explanation_media: Media to attach to a quiz's explanation
            (:attr:`~oxigram.types.Poll.explanation_media`), of the kinds
            ``media`` takes. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The sent message.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given, or both ``correct_option_id`` and ``correct_option_ids``,
            or when media of a kind the poll, its explanation or an option
            can't hold is given.

    Example:
        ```python
        from oxigram import enums

        await app.send_poll(chat_id, "Lunch?", ["Pizza", "Sushi", "Salad"])

        # A quiz
        await app.send_poll(
            chat_id,
            "2 + 2 = ?",
            ["3", "4", "5"],
            type=enums.PollType.QUIZ,
            correct_option_id=1,
            explanation="Basic arithmetic.",
        )
        ```
    """
    if correct_option_id is not None and correct_option_ids is not None:
        raise ValueError("give either correct_option_id or correct_option_ids")
    extras: dict[str, Any] = {}
    if question_parse_mode is not None or question_entities:
        question, extras["question_entities"] = await self._parse_text_entities(
            question, question_parse_mode, question_entities
        )
    # files go beside the poll as album members do; the media slots name
    # them by index
    files: list[tuple[Any, Any | None, dict[str, Any]]] = []
    live_videos: list[Any] = []

    def add_media(value: Any, allowed: frozenset[str], what: str) -> dict[str, Any] | None:
        if value is None:
            return None
        kind = getattr(value, "_kind", "")
        if not isinstance(value, InputMedia) or kind not in allowed:
            raise ValueError(f"{value.__class__.__name__} can't be attached to {what}")
        if kind in _PLACE_KINDS:
            return value._to_native_meta()
        live_video = None
        if kind == "live_photo":
            # the still photo is the file; its video rides beside it
            live_video, _ = _normalize_media_input(value.media, None, "live photo")
            file, file_name = _normalize_media_input(getattr(value, "photo", None), None, "photo")
        else:
            file, file_name = _normalize_media_input(value.media, None, kind)
        meta = {**value._to_native_meta(), "file_name": file_name}
        files.append((file, _normalize_thumb(getattr(value, "thumb", None)), meta))
        live_videos.append(live_video)
        return {"kind": "file", "index": len(files) - 1}

    texts: list[str] = []
    option_entities: list[list[dict[str, Any]] | None] = []
    option_media: list[dict[str, Any] | None] = []
    for option in options:
        if isinstance(option, InputPollOption):
            text, entities = await self._parse_text_entities(
                option.text, option.text_parse_mode, option.text_entities
            )
            option_media.append(add_media(option.media, _OPTION_MEDIA, "a poll option"))
        else:
            text, entities = option, None
            option_media.append(None)
        texts.append(text)
        option_entities.append(entities)
    if any(option_entities):
        extras["option_entities"] = option_entities
    if any(option_media):
        extras["option_media"] = option_media
    if media is not None:
        extras["media"] = add_media(media, _POLL_MEDIA, "a poll")
    if explanation_media is not None:
        extras["explanation_media"] = add_media(
            explanation_media, _POLL_MEDIA, "a quiz explanation"
        )
    if description:
        extras["description"], extras["description_entities"] = await self._parse_text_entities(
            description, description_parse_mode, description_entities
        )
    if correct_option_ids is not None:
        extras["correct_option_ids"] = list(correct_option_ids)
    if allows_revoting is not None:
        extras["allows_revoting"] = allows_revoting
    for key, value in (
        ("shuffle_options", shuffle_options),
        ("allow_adding_options", allow_adding_options),
        ("hide_results_until_closes", hide_results_until_closes),
        ("members_only", members_only),
    ):
        if value:
            extras[key] = True
    if country_codes:
        extras["country_codes"] = [code.upper() for code in country_codes]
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
        texts,
        is_anonymous,
        type == PollType.QUIZ,
        bool(allows_multiple_answers),
        correct_option_id,
        solution,
        parsed_solution_entities,
        open_period or None,
        datetime_to_timestamp(close_date),
        bool(is_closed),
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            business_connection_id=business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
        extras or None,
        files or None,
        live_videos if any(live_videos) else None,
    )
