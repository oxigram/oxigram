"""`Client.get_chat_members` — iterate over the members of a chat."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from ...enums import ChatMembersFilter
from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client

_PAGE = 200


async def get_chat_members(
    self: Client,
    chat_id: int | str,
    query: str = "",
    limit: int = 0,
    filter: ChatMembersFilter = ChatMembersFilter.SEARCH,
) -> AsyncGenerator[ChatMember, None]:
    """Iterate over the members of a chat.

    Members are fetched 200 at a time as you iterate. In supergroups and
    channels ``filter`` picks which members to list and ``query`` narrows some
    filters by name. Basic groups ignore both and list every member.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        query: Only list members whose name or username matches this text.
            Used by the :attr:`~oxigram.enums.ChatMembersFilter.SEARCH`,
            :attr:`~oxigram.enums.ChatMembersFilter.BANNED` and
            :attr:`~oxigram.enums.ChatMembersFilter.RESTRICTED` filters; the
            others ignore it.
        limit: How many members to yield at most. ``0``, the default, yields
            all of them.
        filter: Which members to list, as a
            :class:`~oxigram.enums.ChatMembersFilter`: everyone (the default,
            :attr:`~oxigram.enums.ChatMembersFilter.SEARCH`), banned or
            restricted members, bots, recent members or administrators.

    Yields:
        The chat's members, in the order Telegram lists them.

    Example:
        ```python
        from oxigram import enums

        async for member in app.get_chat_members(chat_id):
            print(member.user.id, member.status)

        async for admin in app.get_chat_members(
            chat_id, filter=enums.ChatMembersFilter.ADMINISTRATORS
        ):
            print(admin.user.first_name)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    served = 0
    offset = 0
    while served < total:
        payload = await self._call(
            self._require_client().get_chat_members,
            resolved,
            query,
            ChatMembersFilter(filter).value,
            offset,
            min(_PAGE, total - served),
        )
        members = payload["members"]
        if not members:
            return
        for member in members:
            yield ChatMember._from_dict(member, self)
            served += 1
            if served >= total:
                return
        offset += len(members)
