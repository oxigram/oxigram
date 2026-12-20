"""Ephemeral messages, past Pyrogram 2.0.106: messages in a chat that only
their receiver and the bot see."""

from __future__ import annotations

from .object import Object


class EphemeralMessageParameters(Object):
    """How to send a message as an ephemeral one, which only its receiver
    and the bot see.

    Pass one as the ``ephemeral_message_parameters`` of the send methods that
    take it, such as :meth:`Client.send_message`. Name the receiver, or the
    callback query the message answers (it then goes to the user who pressed
    the button), or both. The sent message's
    :attr:`~oxigram.types.Message.ephemeral_message_id` addresses it later.
    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        receiver_user_id (int | str): The user who sees the message: a numeric
            user id or a username (with or without ``@``).
        callback_query_id (str): The id of the callback query the message
            answers. Without ``receiver_user_id``, the message goes to the
            user who pressed the button, in the chat of the button's message
            (not in channel direct messages chats).
        replace_callback_query_message (bool): Show the message in place of
            the message with the pressed button, for its receiver.

    Example:
        ```python
        from oxigram.types import EphemeralMessageParameters

        @app.on_callback_query()
        async def pressed(client, callback_query):
            await client.send_message(
                callback_query.message.chat.id,
                "Only you can see this",
                ephemeral_message_parameters=EphemeralMessageParameters(
                    callback_query_id=callback_query.id
                ),
            )
        ```
    """

    def __init__(
        self,
        receiver_user_id: int | str | None = None,
        callback_query_id: str | None = None,
        replace_callback_query_message: bool | None = None,
    ) -> None:
        self.receiver_user_id = receiver_user_id
        self.callback_query_id = callback_query_id
        self.replace_callback_query_message = replace_callback_query_message


__all__ = ["EphemeralMessageParameters"]
