"""`Client.edit_message_widget_data` — change the data of a widget in a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def edit_message_widget_data(
    self: Client,
    chat_id: int | str | None = None,
    message_id: int | None = None,
    *,
    inline_message_id: str | None = None,
    public_data: str | None = None,
    chat_data: str | None = None,
) -> bool:
    """Change the data of the HTML widget in a message the bot sent, or that
    was sent through it in inline mode.

    The widget's public data of a shared widget changes in every message
    with it, at most once per second. Bots only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
            Needed without ``inline_message_id``.
        message_id: The id of the message with the widget. Needed without
            ``inline_message_id``.
        inline_message_id: The id of the inline message with the widget,
            instead of ``chat_id`` and ``message_id``.
        public_data: The widget's new public data, 0-1024 bytes; an empty
            string removes it. Left out, it stays as it is.
        chat_data: The widget's new data in this message, 0-1024 bytes; an
            empty string removes it. Left out, it stays as it is.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When neither ``inline_message_id`` nor both ``chat_id``
            and ``message_id`` are given.

    Example:
        ```python
        await app.edit_message_widget_data(chat_id, message_id, chat_data='{"score": 3}')
        ```
    """
    native = self._require_client()
    if inline_message_id is not None:
        return bool(
            await self._call(
                native.edit_inline_widget_data, inline_message_id, public_data, chat_data
            )
        )
    if chat_id is None or message_id is None:
        raise ValueError("pass inline_message_id, or both chat_id and message_id")
    return bool(
        await self._call(
            native.edit_message_widget_data,
            await self._resolve_chat_id(chat_id),
            message_id,
            public_data,
            chat_data,
        )
    )
