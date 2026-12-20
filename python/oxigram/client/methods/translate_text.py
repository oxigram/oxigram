"""`Client.translate_text` — translate a text."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import TranslatedText

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client


async def translate_text(
    self: Client,
    text: str,
    to_language_code: str,
    *,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    tone: str | None = None,
) -> TranslatedText:
    """Translate a text with Telegram's translator.

    The formatting is kept. User accounts only; translating needs Telegram
    Premium outside channels that enabled it. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        text: The text to translate.
        to_language_code: The language to translate to, as a two-letter ISO
            639-1 code such as ``"en"``.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities in ``text``, instead of parsing it with
            ``parse_mode``.
        tone: The style of the translation, as Telegram names it (such as
            ``"formal"``). Left out, the usual style.

    Returns:
        The translation, with its formatting.

    Example:
        ```python
        translated = await app.translate_text("Olá, mundo!", "en")
        print(translated.text)
        ```
    """
    message, native_entities = await self._parse_text_entities(text, parse_mode, entities)
    payload = await self._call(
        self._require_client().translate_text, message, to_language_code, native_entities, tone
    )
    return TranslatedText._parse(self, payload)
