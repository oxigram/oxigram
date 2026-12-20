"""`Client.replace_sticker_in_set` — swap a sticker of a set for another."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stickers import _sticker_input

if TYPE_CHECKING:
    from ...types import InputSticker
    from .. import Client


async def replace_sticker_in_set(
    self: Client, user_id: int | str, name: str, old_sticker: str, sticker: InputSticker
) -> bool:
    """Replace a sticker of a set the bot made with another, in the same
    place.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The set's owner: a numeric user id or a username (with or
            without ``@``).
        name: The set's short name. Telegram finds the set from
            ``old_sticker``; the name is accepted for the Bot API's
            signature.
        old_sticker: The ``file_id`` of the sticker to replace.
        sticker: The new sticker. Its file is uploaded to the owner's chat
            first when it isn't a file id.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When ``sticker`` isn't an :class:`~oxigram.types.InputSticker`.

    Example:
        ```python
        from oxigram.types import InputSticker

        old = (await app.get_sticker_set("cats_by_my_bot")).stickers[0]
        await app.replace_sticker_in_set(
            user_id, "cats_by_my_bot", old.file_id, InputSticker("new.webp", "static", ["😺"])
        )
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    value, item = _sticker_input(sticker)
    return bool(
        await self._call(
            self._require_client().replace_sticker_in_set, resolved, old_sticker, value, item
        )
    )
