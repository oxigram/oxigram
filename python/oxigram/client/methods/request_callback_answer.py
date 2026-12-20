"""`Client.request_callback_answer` — press an inline button as a user."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def request_callback_answer(
    self: Client,
    chat_id: int | str,
    message_id: int,
    callback_data: str | bytes,
    timeout: int = 10,
) -> Any:
    """Press a callback button of a bot's message and get the bot's answer.

    For user accounts. The press is sent once and not retried if the bot is
    late.

    Args:
        chat_id: The chat with the message: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        message_id: The id of the message with the button.
        callback_data: The button's callback data. A string is encoded as UTF-8.
        timeout: How many seconds to wait for the bot's answer.

    Returns:
        The bot's answer as Telegram's raw ``messages.BotCallbackAnswer``, as
        Pyrogram returns it: its ``message``, ``alert`` and ``url`` fields hold
        what the bot answered.

    Raises:
        TimeoutError: When the bot doesn't answer within ``timeout`` seconds.

    Example:
        ```python
        answer = await app.request_callback_answer("username", message.id, "like")
        print(answer.message)
        ```
    """
    from ... import raw

    data = callback_data.encode() if isinstance(callback_data, str) else callback_data
    request = raw.functions.messages.GetBotCallbackAnswer(
        peer=await self.resolve_peer(chat_id), msg_id=message_id, data=data
    )
    try:
        return await self.invoke(request, retries=0, timeout=timeout)
    except TimeoutError:
        raise TimeoutError("The bot didn't answer in time") from None
