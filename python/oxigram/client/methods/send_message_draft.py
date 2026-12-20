"""`Client.send_message_draft` — stream a message while it's being generated."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client


async def send_message_draft(
    self: Client,
    chat_id: int | str,
    draft_id: int,
    text: str = "",
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    *,
    message_thread_id: int | None = None,
    can_stop: bool | None = None,
    keep_on_stop: bool | None = None,
) -> bool:
    """Stream a partial message to a user while it's being generated.

    The user sees the draft as a temporary preview for about 30 seconds: call
    it again with the same ``draft_id`` and more text to animate the change,
    and once the text is final, send it with :meth:`Client.send_message` to
    keep it in the chat. Bots only, in private chats. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        chat_id: The private chat to stream to: a numeric chat id or a
            username (with or without ``@``).
        draft_id: The draft's id, any number but ``0``. A draft sent again
            with the same id replaces the previous one with an animation; a
            new id replaces it without one.
        text: The text so far, up to 4096 characters after parsing. Empty
            shows a "Thinking…" placeholder.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities to send with ``text``, instead of
            parsing it. ``text`` is then sent verbatim.
        message_thread_id: The topic of the private chat to stream to, by the
            id of its first message, when the bot has topics in private chats.
        can_stop: Show the user a button to stop the drafts. Pressing it
            sends the bot a :class:`~oxigram.types.MessageGenerationStopped`
            update (see :attr:`~oxigram.Client.on_stopped_message_generation`).
        keep_on_stop: Keep the draft in the chat when the user presses the
            stop button. It still disappears after a short while, or when the
            bot sends a message: send it as a message to keep it.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``draft_id`` is ``0``.

    Example:
        ```python
        answer = ""
        async for chunk in generate_reply(prompt):
            answer += chunk
            await app.send_message_draft(chat_id, 1, answer, can_stop=True)
        await app.send_message(chat_id, answer)
        ```
    """
    if not draft_id:
        raise ValueError("draft_id must be non-zero")
    text, parsed_entities = await self._parse_text_entities(text or "", parse_mode, entities)
    return bool(
        await self._call(
            self._require_client().send_message_draft,
            await self._resolve_chat_id(chat_id),
            int(draft_id),
            text,
            parsed_entities,
            message_thread_id,
            bool(can_stop),
            bool(keep_on_stop),
        )
    )
