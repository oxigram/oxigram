"""`Client.set_sticker_mask_position` — move a mask sticker on the face."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import MaskPosition
    from .. import Client


async def set_sticker_mask_position(
    self: Client, sticker: str, mask_position: MaskPosition
) -> bool:
    """Change where a mask sticker of a set the bot made goes on a face.

    Bots only, for mask sets. New in oxigram, past Pyrogram 2.0.106.

    Args:
        sticker: The sticker's ``file_id``.
        mask_position: Where the mask goes. Telegram can't take a mask
            position away, so one is required.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import MaskPosition

        await app.set_sticker_mask_position(sticker.file_id, MaskPosition("eyes", scale=1.5))
        ```
    """
    return bool(
        await self._call(
            self._require_client().change_sticker,
            sticker,
            mask_position=mask_position._write(),
        )
    )
