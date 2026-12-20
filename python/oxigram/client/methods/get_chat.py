"""`Client.get_chat` — up to date information about a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from ... import errors
from ...types import Chat, ChatPreview, ChatShareTheme, TonWalletCard

if TYPE_CHECKING:
    from ...types import Message
    from .. import Client


async def get_chat(self: Client, chat_id: int | str) -> Chat | ChatPreview:
    """Get up to date information about a chat.

    The chat comes with its full details: description, member count, invite
    link, linked chat and pinned message among them. The returned chat (and
    the chats it leads to, if any) is bound to this client, so its shortcut
    methods work.

    ``chat_id`` may also be an invite link. If you can already see the chat it
    leads to (as a member, for example), you get that chat; otherwise you get a
    :class:`~oxigram.types.ChatPreview` with what the link shows to
    non-members.

    Args:
        chat_id: The chat to look up: a numeric chat id, a username (with or
            without ``@``), ``"me"`` / ``"self"`` for your own account, or an
            invite link (``https://t.me/+...`` or ``https://t.me/joinchat/...``).

    Returns:
        The chat, or a preview of it when ``chat_id`` is an invite link to a
        chat you haven't joined.

    Example:
        ```python
        chat = await app.get_chat("username")
        print(chat.title, chat.members_count)

        preview = await app.get_chat("https://t.me/+AbCdEf123456")
        ```
    """
    match = self.INVITE_LINK_RE.match(str(chat_id))
    if match:
        invite = await self._call(self._require_client().check_chat_invite, match.group(1))
        if "preview" in invite:
            return ChatPreview(**invite["preview"])
        chat_id = invite["chat_id"]
    resolved = await self._resolve_chat_id(chat_id)
    data: dict[str, Any] = await self._call(self._require_client().get_chat, resolved)
    pinned_message_id: int | None = data.pop("pinned_message_id", None)
    chat = Chat._from_dict(data)
    if chat is None:
        raise errors.OxigramError(f"the native core returned no chat for id {resolved}")
    if pinned_message_id:
        chat.pinned_message = cast(
            "Message | None", await self.get_messages(resolved, pinned_message_id)
        )
    for related in (chat.linked_chat, chat.personal_chat, chat.parent_chat):
        if related is not None:
            related._bind(self)
    if chat.guard_bot is not None:
        chat.guard_bot._client = self
    # their unique gifts' publisher chats are bound to this client
    if data.get("share_theme"):
        chat.share_theme = ChatShareTheme._from_dict(self, data["share_theme"])
    if data.get("ton_wallet_card"):
        chat.ton_wallet_card = TonWalletCard._from_dict(self, data["ton_wallet_card"])
    if chat.business_intro is not None and chat.business_intro.sticker is not None:
        await chat.business_intro.sticker._resolve_set_name(self)
    return chat._bind(self)
