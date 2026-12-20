"""`Client.verify_chat` — verify a chat on behalf of the bot's organization."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client


async def verify_chat(
    self: Client,
    chat_id: int | str,
    custom_description: str | None = None,
    custom_description_parse_mode: ParseMode | None = None,
    custom_description_entities: list[MessageEntity] | None = None,
) -> bool:
    """Verify a chat on behalf of the organization the bot represents.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a bot, supergroup or channel, by numeric chat id or
            username (with or without ``@``).
        custom_description: A description of the verification, 0-70
            characters. Leave it out unless the organization may give its own.
        custom_description_parse_mode: How to parse custom_description;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it. Only text links are kept.
        custom_description_entities: Formatting entities to send with
            ``custom_description``, instead of parsing it.
            ``custom_description`` is then sent verbatim.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.verify_chat("channel_username", custom_description="Our partner")
        ```
    """
    text, entities = await self._parse_text_entities(
        custom_description or "", custom_description_parse_mode, custom_description_entities
    )
    return bool(
        await self._call(
            self._require_client().set_custom_verification,
            await self._resolve_chat_id(chat_id),
            True,
            text or None,
            entities,
        )
    )
