"""`Client.invite_users_to_bot` — invite users to the private chat with an owned bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def invite_users_to_bot(
    self: Client, bot_id: int | str, user_ids: int | str | list[int | str]
) -> bool:
    """Invite users to the private chat with a bot the account owns.

    The bot may then write to them: each gets a service message with
    :class:`~oxigram.types.WriteAccessAllowed` whose ``inviter`` is the
    account. It is what the ``https://t.me/botinvite/<bot_username>`` link
    does. Users only, for the bot's owner. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        bot_id: The bot: a numeric user id or a username (with or without
            ``@``).
        user_ids: The users to invite, up to 10 at once: a numeric user id
            or a username (with or without ``@``), or a list of them.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.invite_users_to_bot("my_helper_bot", [friend_id, "alice"])
        ```
    """
    users = user_ids if isinstance(user_ids, list) else [user_ids]
    return bool(
        await self._call(
            self._require_client().invite_users_to_bot,
            await self._resolve_chat_id(bot_id),
            [await self._resolve_chat_id(user) for user in users],
        )
    )
