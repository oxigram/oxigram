"""`Client.send_gift` — send a gift, paid in Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity
    from .. import Client


async def send_gift(
    self: Client,
    gift_id: str | int,
    *,
    user_id: int | str | None = None,
    chat_id: int | str | None = None,
    pay_for_upgrade: bool = False,
    text: str | None = None,
    text_parse_mode: ParseMode | None = None,
    text_entities: list[MessageEntity] | None = None,
) -> bool:
    """Send a gift to a user or a channel, paid in Telegram Stars from the
    account's balance.

    Gifts a bot sends can't be converted to Stars by their receiver. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        gift_id: The gift to send, as :attr:`~oxigram.types.Gift.id` holds it
            (see :meth:`Client.get_available_gifts`). Limited gifts can't be
            sent to channels.
        user_id: The user who gets the gift: a numeric user id or a username
            (with or without ``@``). Give this or ``chat_id``.
        chat_id: The channel that gets the gift: a numeric chat id or a
            username (with or without ``@``). Give this or ``user_id``.
        pay_for_upgrade: Also pay for upgrading the gift to a unique one, so
            the receiver can upgrade it for free.
        text: A text shown with the gift, 0-128 characters.
        text_parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
            Only bold, italic, underline, strikethrough, spoiler, custom emoji
            and date-time formatting is kept.
        text_entities: Formatting entities to send with ``text``, instead of
            parsing it. ``text`` is then sent verbatim.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When neither or both of ``user_id`` and ``chat_id`` are
            given.

    Example:
        ```python
        gifts = await app.get_available_gifts()
        await app.send_gift(gifts.gifts[0].id, user_id="username", text="Thanks!")
        ```
    """
    if (user_id is None) == (chat_id is None):
        raise ValueError("give either user_id or chat_id")
    receiver = user_id if user_id is not None else chat_id
    assert receiver is not None
    message, entities = await self._parse_text_entities(text or "", text_parse_mode, text_entities)
    await self._call(
        self._require_client().send_gift,
        await self._resolve_chat_id(receiver),
        int(gift_id),
        pay_for_upgrade,
        message or None,
        entities,
    )
    return True
