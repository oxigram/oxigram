"""`Client.set_my_profile_photo` — change the bot's profile photo."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import InputProfilePhotoAnimated, InputProfilePhotoStatic
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from ...types import InputProfilePhoto
    from .. import Client


async def set_my_profile_photo(self: Client, photo: InputProfilePhoto) -> bool:
    """Change the bot's profile photo.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        photo: The new photo: an :class:`~oxigram.types.InputProfilePhotoStatic`
            or an :class:`~oxigram.types.InputProfilePhotoAnimated`.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When ``photo`` is neither an
            :class:`~oxigram.types.InputProfilePhotoStatic` nor an
            :class:`~oxigram.types.InputProfilePhotoAnimated`.

    Example:
        ```python
        from oxigram.types import InputProfilePhotoStatic

        await app.set_my_profile_photo(InputProfilePhotoStatic("photo.jpg"))
        ```
    """
    native = self._require_client().set_my_profile_photo
    if isinstance(photo, InputProfilePhotoStatic):
        value, _ = _normalize_media_input(photo.photo, None, "photo")
        result = await self._call(native, value, None, None)
    elif isinstance(photo, InputProfilePhotoAnimated):
        value, _ = _normalize_media_input(photo.animation, None, "animation")
        result = await self._call(native, None, value, photo.main_frame_timestamp)
    else:
        raise TypeError(
            f"{type(photo).__name__} is not a profile photo: use InputProfilePhotoStatic or "
            "InputProfilePhotoAnimated"
        )
    return bool(result)
