"""`Client.show_gift` — show a gift on its owner's profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def show_gift(self: Client, owned_gift_id: str) -> bool:
    """Show a gift you received on your profile, or one of a channel you
    manage on the channel's.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            or :attr:`~oxigram.types.OwnedGiftUnique.owned_gift_id` holds it
            (see :meth:`Client.get_chat_gifts`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        page = await app.get_chat_gifts("me", exclude_saved=True)
        for gift in page.gifts:
            await app.show_gift(gift.owned_gift_id)
        ```
    """
    return bool(await self._call(self._require_client().save_gift, owned_gift_id, True))
