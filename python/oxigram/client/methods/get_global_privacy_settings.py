"""`Client.get_global_privacy_settings` — your account-wide privacy settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import GlobalPrivacySettings

if TYPE_CHECKING:
    from .. import Client


async def get_global_privacy_settings(self: Client) -> GlobalPrivacySettings:
    """Get your account-wide privacy settings: archiving, read marks, who
    may start chats with you and at what price, and which gifts you accept.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The settings.

    Example:
        ```python
        settings = await app.get_global_privacy_settings()
        print(settings.hide_read_marks, settings.incoming_paid_message_star_count)
        ```
    """
    payload = await self._call(self._require_client().get_global_privacy_settings)
    return GlobalPrivacySettings._from_dict(payload)
