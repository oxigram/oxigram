from __future__ import annotations

from .handler import Handler


class ChatMemberUpdatedHandler(Handler):
    """A handler for members joining, leaving, or being promoted, restricted or banned.

    The callback is called as ``async def callback(client, update)`` with a
    :class:`~oxigram.types.ChatMemberUpdated`.

    The decorator form is :attr:`~oxigram.Client.on_chat_member_updated`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ChatMemberUpdatedHandler


        async def member_changed(client, update):
            print(update.old_chat_member, update.new_chat_member)


        app.add_handler(ChatMemberUpdatedHandler(member_changed))
        ```
    """
