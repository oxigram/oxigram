"""`Client.update_color` — change the account's name or profile color."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def update_color(
    self: Client,
    color: int | None,
    background_emoji_id: int | None = None,
    *,
    for_profile: bool = False,
) -> bool:
    """Change the color of your name and replies, or of your profile page.

    Telegram Premium only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        color: The color's id (:attr:`Chat.accent_color_id` and
            :attr:`Chat.profile_accent_color_id` show the current ones).
            ``None`` with no ``background_emoji_id`` restores the default.
        background_emoji_id: The id of the custom emoji drawn as a pattern
            behind your replies, or on your profile page.
        for_profile: Change the color of your profile page instead of the
            color of your name.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.update_color(5, background_emoji_id=5368324170671202286)

        # The profile page
        await app.update_color(2, for_profile=True)
        ```
    """
    return bool(
        await self._call(
            self._require_client().update_color, color, background_emoji_id, for_profile
        )
    )
