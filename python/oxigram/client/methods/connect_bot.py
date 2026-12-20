"""`Client.connect_bot` — let a bot manage your business chats."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BusinessRecipients

if TYPE_CHECKING:
    from ...types import BusinessBotRights
    from .. import Client

_ALL_RIGHTS = (
    "can_reply",
    "can_read_messages",
    "can_delete_sent_messages",
    "can_delete_all_messages",
    "can_edit_name",
    "can_edit_bio",
    "can_edit_profile_photo",
    "can_edit_username",
    "can_change_gift_settings",
    "can_view_gifts_and_stars",
    "can_convert_gifts_to_stars",
    "can_transfer_and_upgrade_gifts",
    "can_transfer_stars",
    "can_manage_stories",
)


async def connect_bot(
    self: Client,
    bot_id: int | str,
    recipients: BusinessRecipients | None = None,
    rights: BusinessBotRights | None = None,
) -> bool:
    """Connect a bot to your business account, or change what a connected
    bot manages and may do.

    The bot must support business connections
    (:attr:`~oxigram.types.User.can_connect_to_business`). Needs Telegram
    Business. User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        bot_id: The bot: a numeric user id or a username (with or without
            ``@``).
        recipients: The private chats the bot manages. Left out, every
            existing and new chat.
        rights: What the bot may do in them. Left out, the rights Telegram
            gives by default.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BusinessBotRights, BusinessRecipients

        await app.connect_bot(
            "my_assistant_bot",
            BusinessRecipients(select_non_contacts=True),
            BusinessBotRights(can_reply=True, can_read_messages=True),
        )
        ```
    """
    if recipients is None:
        recipients = BusinessRecipients(select_existing_chats=True, select_new_chats=True)
    granted = (
        None if rights is None else {name: bool(getattr(rights, name)) for name in _ALL_RIGHTS}
    )
    return bool(
        await self._call(
            self._require_client().update_connected_bot,
            await self._resolve_chat_id(bot_id),
            await recipients._to_dict(self),
            granted,
        )
    )
