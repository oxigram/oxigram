from __future__ import annotations

from .handler import Handler


class StoryHandler(Handler):
    """A handler for stories being posted, edited or deleted by chats the account follows.

    The callback is called as ``async def callback(client, story)`` with a
    :class:`~oxigram.types.Story`. User accounts only.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_story`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import StoryHandler


        async def story(client, story):
            print(story.chat.id, story.id)


        app.add_handler(StoryHandler(story))
        ```
    """
