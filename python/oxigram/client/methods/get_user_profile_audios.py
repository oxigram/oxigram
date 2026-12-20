"""`Client.get_user_profile_audios` — the audios on a user's profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types.profile_audios import UserProfileAudios

if TYPE_CHECKING:
    from .. import Client


async def get_user_profile_audios(
    self: Client,
    user_id: int | str,
    offset: int = 0,
    limit: int = 100,
) -> UserProfileAudios:
    """Get the audios a user added to their profile.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user whose profile audios to get: a numeric user id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for
            yourself.
        offset: How many audios to skip from the start of the list.
        limit: How many audios to return, 1 to 100.

    Returns:
        The audios asked for, with how many the profile has in all.

    Example:
        ```python
        profile = await app.get_user_profile_audios("durov", limit=10)
        for audio in profile.audios:
            print(audio.performer, "-", audio.title)
        ```
    """
    reply = await self._call(
        self._require_client().get_user_profile_audios,
        await self._resolve_chat_id(user_id),
        offset,
        limit,
    )
    return UserProfileAudios._parse(reply)
