from __future__ import annotations

from .handler import Handler


class CallbackQueryHandler(Handler):
    """A handler for presses of inline keyboard buttons.

    The callback is called as ``async def callback(client, callback_query)``
    with a :class:`~oxigram.types.CallbackQuery`.

    The decorator form is :attr:`~oxigram.Client.on_callback_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import CallbackQueryHandler


        async def pressed(client, callback_query):
            await callback_query.answer("Done")


        app.add_handler(CallbackQueryHandler(pressed))
        ```
    """
