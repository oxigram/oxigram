"""`Client.send_chat_action` — tell the other party something is happening."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...enums import ChatAction

if TYPE_CHECKING:
    from .. import Client


def _action_name(action: Any) -> str:
    """The wire name of a chat action — Pyrogram's ``action.name.lower()``.

    A `ChatAction` member (the intended input) or its string value both
    work; anything that names no member is refused the way Pyrogram's
    ``Raises:`` contract describes.
    """
    if isinstance(action, ChatAction):
        return action.name.lower()
    # The raw value ("typing") or a member name ("TYPING") — same word.
    value = getattr(action, "value", action)
    name = str(value).upper()
    try:
        return ChatAction[name].name.lower()
    except KeyError:
        raise ValueError(f"invalid chat action {action!r}") from None


async def send_chat_action(
    self: Client,
    chat_id: int | str,
    action: Any,
) -> bool:
    """Tell the other party that something is happening on your side.

    Returns ``True`` on success, like Pyrogram.

    ``action`` picks a :obj:`~oxigram.enums.ChatAction` — ``TYPING`` for
    the "typing…" indicator, ``UPLOAD_VIDEO`` while a video goes up,
    ``CANCEL`` to stop the current one, and so on.
    """
    name = _action_name(action)
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().send_chat_action, resolved, name))
