"""`Client.disconnect_bot` — stop a bot from managing your business chats."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def disconnect_bot(self: Client, bot_id: int | str) -> bool:
    """Disconnect a bot from your business account.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        bot_id: The bot: a numeric user id or a username (with or without
            ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.disconnect_bot("my_assistant_bot")
        ```
    """
    return bool(
        await self._call(
            self._require_client().update_connected_bot,
            await self._resolve_chat_id(bot_id),
            {},
            None,
            True,
        )
    )
