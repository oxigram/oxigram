"""`Client.hide_gift` — hide a gift from its owner's profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def hide_gift(self: Client, owned_gift_id: str) -> bool:
    """Hide a gift you received from your profile, or one of a channel you
    manage from the channel's.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            or :attr:`~oxigram.types.OwnedGiftUnique.owned_gift_id` holds it
            (see :meth:`Client.get_chat_gifts`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.hide_gift(gift.owned_gift_id)
        ```
    """
    return bool(await self._call(self._require_client().save_gift, owned_gift_id, False))
