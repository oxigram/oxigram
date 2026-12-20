"""`Client.set_business_away_message` — answer with a quick reply while away."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import BusinessAwayMessageSettings
    from .. import Client


async def set_business_away_message(
    self: Client, settings: BusinessAwayMessageSettings | None = None
) -> bool:
    """Turn on, change or turn off the away message of your business.

    The away message is a quick reply sent to messages that arrive while the
    business is away. Needs Telegram Business. User accounts only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        settings: The quick reply to send, to which chats, and when.
            ``None``, the default, turns the away message off.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import (
            BusinessAwayMessageScheduleOutsideOfOpeningHours,
            BusinessAwayMessageSettings,
            BusinessRecipients,
        )

        shortcut = (await app.get_quick_replies())[0]
        await app.set_business_away_message(
            BusinessAwayMessageSettings(
                shortcut_id=shortcut.id,
                recipients=BusinessRecipients(
                    select_existing_chats=True, select_new_chats=True
                ),
                schedule=BusinessAwayMessageScheduleOutsideOfOpeningHours(),
            )
        )
        ```
    """
    payload = (
        None
        if settings is None
        else {
            "shortcut_id": settings.shortcut_id,
            "recipients": await settings.recipients._to_dict(self),
            "schedule": settings.schedule._to_dict(),
            "offline_only": settings.offline_only,
        }
    )
    return bool(await self._call(self._require_client().set_business_away_message, payload))
