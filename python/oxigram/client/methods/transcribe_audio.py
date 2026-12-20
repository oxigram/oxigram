"""`Client.transcribe_audio` — turn a voice message into text."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import TranscribedAudio

if TYPE_CHECKING:
    from .. import Client


async def transcribe_audio(self: Client, chat_id: int | str, message_id: int) -> TranscribedAudio:
    """Turn the speech in a voice message or video note into text.

    Telegram may still be transcribing when it answers
    (:attr:`TranscribedAudio.is_pending`): call it again later for the
    whole text. User accounts only; without Telegram Premium only a few
    transcriptions are free. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).
        message_id: The id of the voice message or video note.

    Returns:
        The text heard so far.

    Example:
        ```python
        result = await app.transcribe_audio(chat_id, message.id)
        print(result.text)
        ```
    """
    payload = await self._call(
        self._require_client().transcribe_audio,
        await self._resolve_chat_id(chat_id),
        message_id,
    )
    return TranscribedAudio._parse(payload)
