from __future__ import annotations

from .handler import Handler


class PollAnswerHandler(Handler):
    """A handler for users changing their answers in non-anonymous polls.

    The callback is called as ``async def callback(client, answer)`` with
    a :class:`~oxigram.types.PollAnswer` naming the voter and the options
    they chose now. Bots get the votes in the polls they sent;
    :attr:`~oxigram.Client.on_poll` keeps getting the poll's new totals.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_poll_answer`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import PollAnswerHandler


        async def voted(client, answer):
            print(answer.poll_id, answer.option_ids)


        app.add_handler(PollAnswerHandler(voted))
        ```
    """
