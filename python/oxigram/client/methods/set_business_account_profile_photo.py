"""`Client.set_business_account_profile_photo` — set a business account's photo."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import InputProfilePhotoAnimated, InputProfilePhotoStatic
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from ...types import InputProfilePhoto
    from .. import Client


async def set_business_account_profile_photo(
    self: Client,
    business_connection_id: str,
    photo: InputProfilePhoto,
    is_public: bool = False,
) -> bool:
    """Change the profile photo of a business account the bot manages.

    Needs the connection's ``can_edit_profile_photo`` right. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        photo: The new photo: an :class:`~oxigram.types.InputProfilePhotoStatic`
            or an :class:`~oxigram.types.InputProfilePhotoAnimated`.
        is_public: Set the public photo instead, the one shown to those the
            account's privacy settings hide the main photo from. An account
            has one public photo.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When ``photo`` is neither an
            :class:`~oxigram.types.InputProfilePhotoStatic` nor an
            :class:`~oxigram.types.InputProfilePhotoAnimated`.

    Example:
        ```python
        from oxigram.types import InputProfilePhotoStatic

        await app.set_business_account_profile_photo(
            connection_id, InputProfilePhotoStatic("photo.jpg")
        )
        ```
    """
    native = self._require_client().set_business_account_profile_photo
    if isinstance(photo, InputProfilePhotoStatic):
        value, _ = _normalize_media_input(photo.photo, None, "photo")
        result = await self._call(native, business_connection_id, value, None, None, is_public)
    elif isinstance(photo, InputProfilePhotoAnimated):
        value, _ = _normalize_media_input(photo.animation, None, "animation")
        result = await self._call(
            native, business_connection_id, None, value, photo.main_frame_timestamp, is_public
        )
    else:
        raise TypeError(
            f"{type(photo).__name__} is not a profile photo: use InputProfilePhotoStatic or "
            "InputProfilePhotoAnimated"
        )
    return bool(result)
