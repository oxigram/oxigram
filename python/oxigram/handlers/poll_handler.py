from __future__ import annotations

from .handler import Handler


class PollHandler(Handler):
    """A handler for changes to polls, such as new votes or a poll closing.

    The callback is called as ``async def callback(client, poll)`` with the
    :class:`~oxigram.types.Poll` after the change.

    The decorator form is :attr:`~oxigram.Client.on_poll`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import PollHandler


        async def poll_changed(client, poll):
            print(poll.id, poll.total_voter_count)


        app.add_handler(PollHandler(poll_changed))
        ```
    """
