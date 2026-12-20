"""`Client.translate_message_text` — translate messages."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, overload

from ...types import TranslatedText

if TYPE_CHECKING:
    from .. import Client


@overload
async def translate_message_text(
    self: Client,
    chat_id: int | str,
    message_ids: int,
    to_language_code: str,
    tone: str | None = None,
) -> TranslatedText: ...


@overload
async def translate_message_text(
    self: Client,
    chat_id: int | str,
    message_ids: Iterable[int],
    to_language_code: str,
    tone: str | None = None,
) -> list[TranslatedText]: ...


async def translate_message_text(
    self: Client,
    chat_id: int | str,
    message_ids: int | Iterable[int],
    to_language_code: str,
    tone: str | None = None,
) -> TranslatedText | list[TranslatedText]:
    """Translate the text or caption of messages with Telegram's translator.

    The formatting is kept. User accounts only; translating needs Telegram
    Premium outside channels that enabled it. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).
        message_ids: A message id, or several.
        to_language_code: The language to translate to, as a two-letter ISO
            639-1 code such as ``"en"``.
        tone: The style of the translation, as Telegram names it (such as
            ``"formal"``). Left out, the usual style.

    Returns:
        The translation of the message, or for several ids a list of
        translations in the same order.

    Example:
        ```python
        translated = await app.translate_message_text(chat_id, message.id, "en")
        print(translated.text)
        ```
    """
    single = isinstance(message_ids, int)
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    payload = await self._call(
        self._require_client().translate_messages,
        await self._resolve_chat_id(chat_id),
        ids,
        to_language_code,
        tone,
    )
    texts = [TranslatedText._parse(self, data) for data in payload]
    return texts[0] if single else texts
