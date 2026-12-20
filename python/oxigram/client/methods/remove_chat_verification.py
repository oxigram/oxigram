"""`Client.remove_chat_verification` — take back the bot's verification of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def remove_chat_verification(self: Client, chat_id: int | str) -> bool:
    """Remove the verification the bot's organization gave a chat with
    :meth:`Client.verify_chat`.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a bot, supergroup or channel, by numeric chat id or
            username (with or without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.remove_chat_verification("channel_username")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_custom_verification,
            await self._resolve_chat_id(chat_id),
            False,
        )
    )
