"""`Client.send_poll` — send a native poll."""

from __future__ import annotations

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
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> Message:
    """Send a poll, or a quiz with one correct answer.

    Telegram checks the poll itself (how many options, how long each one
    is): an invalid poll raises the error Telegram replies with.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        question: The poll's question.
        options: The answer options, in order.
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

    Returns:
        The sent message.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given.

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
        list(options),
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
    )
