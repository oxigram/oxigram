from __future__ import annotations

from .handler import Handler


class UserStatusHandler(Handler):
    """A handler for users going online or offline.

    The callback is called as ``async def callback(client, user)`` with a
    :class:`~oxigram.types.User` carrying its new ``status``.

    The decorator form is :attr:`~oxigram.Client.on_user_status`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import UserStatusHandler


        async def status(client, user):
            print(user.id, user.status)


        app.add_handler(UserStatusHandler(status))
        ```
    """
