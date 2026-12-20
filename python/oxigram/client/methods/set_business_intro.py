"""`Client.set_business_intro` — the start page of empty chats with your business."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import BusinessIntro
    from .. import Client


async def set_business_intro(self: Client, intro: BusinessIntro | None = None) -> bool:
    """Set or remove the intro shown in empty chats with your business.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        intro: The intro's title, text and sticker (a sticker you received,
            by its ``file_id``). ``None``, the default, removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BusinessIntro

        await app.set_business_intro(
            BusinessIntro(title="Welcome!", message="Ask us anything.")
        )
        ```
    """
    if intro is None:
        return bool(await self._call(self._require_client().set_business_intro))
    sticker = intro.sticker.file_id if intro.sticker is not None else None
    return bool(
        await self._call(
            self._require_client().set_business_intro, intro.title, intro.message, sticker
        )
    )
