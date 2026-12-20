"""`Client.set_global_privacy_settings` — change account-wide privacy settings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...types import GlobalPrivacySettings

if TYPE_CHECKING:
    from ...types import AcceptedGiftTypes
    from .. import Client


async def set_global_privacy_settings(
    self: Client,
    *,
    archive_and_mute_new_chats_from_unknown_users: bool | None = None,
    keep_unmuted_chats_archived: bool | None = None,
    keep_chats_from_folders_archived: bool | None = None,
    hide_read_marks: bool | None = None,
    new_chats_require_premium: bool | None = None,
    incoming_paid_message_star_count: int | None = None,
    show_gift_button: bool | None = None,
    accepted_gift_types: AcceptedGiftTypes | None = None,
) -> GlobalPrivacySettings:
    """Change some of your account-wide privacy settings.

    Only the settings you pass change; the others keep their current value.
    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        archive_and_mute_new_chats_from_unknown_users: Archive and mute new
            chats from users who aren't contacts.
        keep_unmuted_chats_archived: Keep unmuted archived chats archived
            when a new message arrives.
        keep_chats_from_folders_archived: Keep archived chats that are in a
            folder archived when a new message arrives.
        hide_read_marks: Hide when you read others' messages (you then don't
            see when they read yours).
        new_chats_require_premium: Only let contacts and Telegram Premium
            users start a chat with you.
        incoming_paid_message_star_count: Charge users who aren't contacts
            this many Telegram Stars for each message they send you; ``0``
            makes messages free. Needs Telegram Premium; exceptions go in
            :attr:`~oxigram.enums.PrivacyKey.NO_PAID_MESSAGES`.
        show_gift_button: Always show a gift button in the message field of
            chats with you.
        accepted_gift_types: The kinds of gifts you accept.

    Returns:
        The settings as Telegram saved them.

    Example:
        ```python
        await app.set_global_privacy_settings(
            hide_read_marks=True, incoming_paid_message_star_count=50
        )
        ```
    """
    changes: dict[str, Any] = {
        "archive_and_mute_new_chats_from_unknown_users": (
            archive_and_mute_new_chats_from_unknown_users
        ),
        "keep_unmuted_chats_archived": keep_unmuted_chats_archived,
        "keep_chats_from_folders_archived": keep_chats_from_folders_archived,
        "hide_read_marks": hide_read_marks,
        "new_chats_require_premium": new_chats_require_premium,
        "incoming_paid_message_star_count": incoming_paid_message_star_count,
        "show_gift_button": show_gift_button,
    }
    if accepted_gift_types is not None:
        changes["accepted_gift_types"] = {
            "unlimited_gifts": accepted_gift_types.unlimited_gifts,
            "limited_gifts": accepted_gift_types.limited_gifts,
            "unique_gifts": accepted_gift_types.unique_gifts,
            "premium_subscription": accepted_gift_types.premium_subscription,
            "gifts_from_channels": accepted_gift_types.gifts_from_channels,
        }
    payload = await self._call(
        self._require_client().set_global_privacy_settings,
        {name: value for name, value in changes.items() if value is not None},
    )
    return GlobalPrivacySettings._from_dict(payload)
