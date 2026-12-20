"""`Client.gift_premium_subscription` — gift Telegram Premium for Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client


async def gift_premium_subscription(
    self: Client,
    user_id: int | str,
    month_count: int,
    star_count: int,
    text: str | None = None,
    text_parse_mode: ParseMode | None = None,
    text_entities: list[MessageEntity] | None = None,
) -> bool:
    """Gift a user a Telegram Premium subscription, paid in Telegram Stars
    from the account's balance.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who gets the subscription: a numeric user id or a
            username (with or without ``@``).
        month_count: How many months the subscription lasts: 3, 6 or 12.
        star_count: How many Stars to pay: 1000 for 3 months, 1500 for 6
            and 2500 for 12. A higher price is refused.
        text: A text shown with the service message about the gift, 0-128
            characters.
        text_parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
            Only bold, italic, underline, strikethrough, spoiler, custom emoji
            and date-time formatting is kept.
        text_entities: Formatting entities to send with ``text``, instead of
            parsing it. ``text`` is then sent verbatim.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.gift_premium_subscription("username", 3, 1000, text="Enjoy!")
        ```
    """
    message, entities = await self._parse_text_entities(text or "", text_parse_mode, text_entities)
    await self._call(
        self._require_client().gift_premium_subscription,
        await self._resolve_chat_id(user_id),
        month_count,
        star_count,
        message or None,
        entities,
    )
    return True
