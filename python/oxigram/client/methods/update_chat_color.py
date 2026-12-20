"""`Client.update_chat_color` — change a channel's name or profile color."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def update_chat_color(
    self: Client,
    chat_id: int | str,
    color: int | None,
    background_emoji_id: int | None = None,
    *,
    for_profile: bool = False,
) -> bool:
    """Change the color of a channel's or supergroup's name, or of its profile page.

    You must be an administrator that can change the chat's info, and the
    chat needs enough boosts for the color. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        chat_id: The channel or supergroup: a numeric chat id or a username
            (with or without ``@``).
        color: The color's id (:attr:`Chat.accent_color_id` and
            :attr:`Chat.profile_accent_color_id` show the current ones).
            ``None`` with no ``background_emoji_id`` restores the default.
        background_emoji_id: The id of the custom emoji drawn as a pattern
            behind the chat's replies, or on its profile page.
        for_profile: Change the color of the profile page instead of the
            color of the name.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.update_chat_color("my_channel", 5)
        ```
    """
    await self._call(
        self._require_client().update_chat_color,
        await self._resolve_chat_id(chat_id),
        color,
        background_emoji_id,
        for_profile,
    )
    return True
