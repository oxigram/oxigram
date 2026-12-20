from __future__ import annotations

from .handler import Handler


class StoryReactionHandler(Handler):
    """A handler for reactions to stories.

    The callback is called as ``async def callback(client, update)`` with a
    :class:`~oxigram.types.StoryReactionUpdated`: the account's own reaction
    (made on another device), or someone's reaction to one of the account's
    stories.

    New in oxigram: not in the ``pyrogram`` and ``hydrogram`` shims.

    The decorator form is :attr:`~oxigram.Client.on_story_reaction`.

    Takes ``callback`` and ``filters`` as :class:`~oxigram.handlers.Handler` does.

    Example:
        ```python
        from oxigram.handlers import StoryReactionHandler


        async def story_reaction(client, update):
            print(update.story_id, update.reaction)


        app.add_handler(StoryReactionHandler(story_reaction))
        ```
    """
