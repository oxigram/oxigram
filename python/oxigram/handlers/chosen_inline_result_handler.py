from __future__ import annotations

from .handler import Handler


class ChosenInlineResultHandler(Handler):
    """A handler for inline results users pick.

    The callback is called as ``async def callback(client, result)`` with a
    :class:`~oxigram.types.ChosenInlineResult`.

    The decorator form is :attr:`~oxigram.Client.on_chosen_inline_result`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ChosenInlineResultHandler


        async def chosen(client, result):
            print(result.result_id)


        app.add_handler(ChosenInlineResultHandler(chosen))
        ```
    """
