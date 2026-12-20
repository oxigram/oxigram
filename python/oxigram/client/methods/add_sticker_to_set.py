"""`Client.add_sticker_to_set` — add a sticker to a set."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stickers import _sticker_input

if TYPE_CHECKING:
    from ...types import InputSticker
    from .. import Client


async def add_sticker_to_set(
    self: Client, user_id: int | str, name: str, sticker: InputSticker
) -> bool:
    """Add a sticker to a set the bot made.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The set's owner: a numeric user id or a username (with or
            without ``@``).
        name: The set's short name.
        sticker: The sticker to add, at the end of the set. Its file is
            uploaded to the owner's chat first when it isn't a file id.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When ``sticker`` isn't an :class:`~oxigram.types.InputSticker`.

    Example:
        ```python
        from oxigram.types import InputSticker

        await app.add_sticker_to_set(
            user_id, "cats_by_my_bot", InputSticker("cat2.webp", "static", ["😸"])
        )
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    value, item = _sticker_input(sticker)
    return bool(
        await self._call(self._require_client().add_sticker_to_set, resolved, name, value, item)
    )
