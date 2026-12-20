"""`Client.send_rich_message_draft` — stream a rich message while it's being generated."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InputRichMessage
    from .. import Client


async def send_rich_message_draft(
    self: Client,
    chat_id: int | str,
    draft_id: int,
    rich_message: InputRichMessage,
    *,
    message_thread_id: int | None = None,
    can_stop: bool | None = None,
    keep_on_stop: bool | None = None,
) -> bool:
    """Stream a partial rich message to a user while it's being generated.

    The user sees the draft as a temporary preview for about 30 seconds: call
    it again with the same ``draft_id`` and more content to animate the
    change, and once the message is final, send it with
    :meth:`Client.send_rich_message` to keep it in the chat. A
    :class:`~oxigram.types.InputRichBlockThinking` block (``<tg-thinking>`` in
    Markdown and HTML) shows a "Thinking…" placeholder, in drafts only. Media
    can only be files already on Telegram, by ``file_id``. Bots only, in
    private chats. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The private chat to stream to: a numeric chat id or a
            username (with or without ``@``).
        draft_id: The draft's id, any number but ``0``. A draft sent again
            with the same id replaces the previous one with an animation; a
            new id replaces it without one.
        rich_message: The message so far.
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
        ValueError: When ``draft_id`` is ``0``, or when the message has not
            exactly one of ``markdown``, ``html`` and ``blocks``.

    Example:
        ```python
        from oxigram.types import InputRichMessage

        answer = ""
        await app.send_rich_message_draft(
            chat_id, 1, InputRichMessage(markdown="<tg-thinking>Thinking…</tg-thinking>")
        )
        async for chunk in generate_reply(prompt):
            answer += chunk
            await app.send_rich_message_draft(
                chat_id, 1, InputRichMessage(markdown=answer), can_stop=True
            )
        await app.send_rich_message(chat_id, InputRichMessage(markdown=answer))
        ```
    """
    if not draft_id:
        raise ValueError("draft_id must be non-zero")
    native, media = await self._rich_message(rich_message)
    return bool(
        await self._call(
            self._require_client().send_rich_message_draft,
            await self._resolve_chat_id(chat_id),
            int(draft_id),
            native,
            media or None,
            message_thread_id,
            bool(can_stop),
            bool(keep_on_stop),
        )
    )
