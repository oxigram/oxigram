"""`Client.send_chat_action` — tell the other party something is happening."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...enums import ChatAction

if TYPE_CHECKING:
    from .. import Client


def _action_name(action: Any) -> str:
    """The wire name of a chat action: a `ChatAction` member, its value or
    its name; anything else raises ``ValueError``."""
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
    *,
    business_connection_id: str | None = None,
) -> bool:
    """Show a status such as "typing…" or "sending a photo…" in a chat.

    Telegram shows the action for a few seconds, or until you send a
    message; repeat the call to keep it showing during a long task.

    Args:
        chat_id: The chat to show the action in: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for
            your own Saved Messages.
        action: The action to show: a :class:`~oxigram.enums.ChatAction`
            member, or its value or name as a string (``"typing"``,
            ``"UPLOAD_PHOTO"``). :attr:`~oxigram.enums.ChatAction.CANCEL` stops
            the current action.
        business_connection_id: The id of the business connection to show the action
            through, in a business account's chat; bots only. A business message's
            :attr:`~oxigram.types.Message.business_connection_id` names it.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``action`` isn't a :class:`~oxigram.enums.ChatAction`
            or the value or name of one.

    Example:
        ```python
        from oxigram import enums

        await app.send_chat_action(chat_id, enums.ChatAction.TYPING)

        # Stop showing it
        await app.send_chat_action(chat_id, enums.ChatAction.CANCEL)
        ```
    """
    name = _action_name(action)
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(
            self._require_client().send_chat_action, resolved, name, business_connection_id
        )
    )
