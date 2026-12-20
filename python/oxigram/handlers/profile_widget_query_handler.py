from __future__ import annotations

from .handler import Handler


class ProfileWidgetQueryHandler(Handler):
    """A handler for queries the bot's profile widget sends to it.

    The callback is called as ``async def callback(client, query)`` with
    a :class:`~oxigram.types.ProfileWidgetQuery`, which the bot answers
    within 15 seconds with :meth:`~oxigram.types.ProfileWidgetQuery.answer`.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_profile_widget_query`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import ProfileWidgetQueryHandler


        async def profile_query(client, query):
            await query.answer(query.data.upper())


        app.add_handler(ProfileWidgetQueryHandler(profile_query))
        ```
    """
