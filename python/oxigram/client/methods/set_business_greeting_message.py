"""`Client.set_business_greeting_message` — greet new chats with a quick reply."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import BusinessGreetingMessageSettings
    from .. import Client


async def set_business_greeting_message(
    self: Client, settings: BusinessGreetingMessageSettings | None = None
) -> bool:
    """Turn on, change or turn off the greeting message of your business.

    The greeting is a quick reply sent to new chats, and to chats that were
    quiet for a while. Needs Telegram Business. User accounts only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        settings: The quick reply to send, to which chats, and after how many
            quiet days. ``None``, the default, turns the greeting off.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BusinessGreetingMessageSettings, BusinessRecipients

        shortcut = (await app.get_quick_replies())[0]
        await app.set_business_greeting_message(
            BusinessGreetingMessageSettings(
                shortcut_id=shortcut.id,
                recipients=BusinessRecipients(select_non_contacts=True),
                inactivity_days=7,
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
            "inactivity_days": settings.inactivity_days,
        }
    )
    return bool(await self._call(self._require_client().set_business_greeting_message, payload))
