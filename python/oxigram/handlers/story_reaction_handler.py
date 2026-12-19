from __future__ import annotations

from .handler import Handler


class StoryReactionHandler(Handler):
    """Handler for a reaction to a story (the account's own, or someone's to the
    account's stories); the callback gets a StoryReactionUpdated. Use via ``Client.add_handler`` or
    ``@Client.on_story_reaction``. Past Pyrogram 2.0.106."""
