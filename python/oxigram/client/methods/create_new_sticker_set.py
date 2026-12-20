"""`Client.create_new_sticker_set` — make a sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stickers import _sticker_input

if TYPE_CHECKING:
    from ...types import InputSticker
    from .. import Client


async def create_new_sticker_set(
    self: Client,
    user_id: int | str,
    name: str,
    title: str,
    stickers: list[InputSticker],
    sticker_type: str = "regular",
    needs_repainting: bool = False,
) -> bool:
    """Create a sticker set owned by a user.

    Bots only. The set can then be changed by the bot that made it. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who will own the set: a numeric user id or a
            username (with or without ``@``).
        name: The set's short name, used in its ``t.me/addstickers`` link: 1
            to 64 characters, letters, digits and underscores, starting with
            a letter and ending in ``_by_<bot username>``.
        title: The set's title, 1 to 64 characters.
        stickers: The set's first 1 to 50 stickers. Their files are uploaded
            to the owner's chat first when they aren't file ids.
        sticker_type: The kind of set: ``"regular"``, ``"mask"`` or
            ``"custom_emoji"``.
        needs_repainting: For custom emoji sets: color the emoji like the
            text they're in (white on dark themes, accent colors in
            statuses).

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When a sticker isn't an :class:`~oxigram.types.InputSticker`.

    Example:
        ```python
        from oxigram.types import InputSticker

        await app.create_new_sticker_set(
            user_id,
            "cats_by_my_bot",
            "Cats",
            [InputSticker("cat.webp", "static", ["😺"])],
        )
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    inputs = [_sticker_input(sticker) for sticker in stickers]
    return bool(
        await self._call(
            self._require_client().create_new_sticker_set,
            resolved,
            name,
            title,
            [value for value, _ in inputs],
            [item for _, item in inputs],
            sticker_type,
            needs_repainting,
        )
    )
