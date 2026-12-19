"""Story read, reaction and stealth-mode updates reach their handlers;
the shims have none of these handlers."""

from __future__ import annotations

import asyncio

import oxigram
import pytest
from oxigram.types import StealthMode, StoriesRead, StoryReactionUpdated

CHAT = {"v": 1, "id": 7, "type": "private", "first_name": "Bob"}
USER = {"v": 1, "id": 7, "is_bot": False, "first_name": "Bob"}


def process(app, envelope):
    asyncio.run(app.dispatcher._process({"v": 1, **envelope}))


@pytest.mark.parametrize(
    ("decorator", "envelope", "check"),
    [
        (
            "on_stories_read",
            {"type": "stories_read", "stories_read": {"chat": CHAT, "max_id": 4}},
            lambda u: isinstance(u, StoriesRead) and u.max_id == 4 and u.chat.id == 7,
        ),
        (
            "on_story_reaction",
            {
                "type": "story_reaction",
                "story_reaction": {
                    "chat": None,
                    "story_id": 3,
                    "user": USER,
                    "actor_chat": None,
                    "reaction": {"emoji": "🔥"},
                    "is_outgoing": False,
                },
            },
            lambda u: (
                isinstance(u, StoryReactionUpdated)
                and (u.story_id, u.user.id, u.reaction.emoji, u.is_outgoing) == (3, 7, "🔥", False)
            ),
        ),
        (
            "on_stealth_mode",
            {
                "type": "stealth_mode",
                "stealth_mode": {"active_until_date": 5, "cooldown_until_date": 9},
            },
            lambda u: isinstance(u, StealthMode) and u.cooldown_until_date is not None,
        ),
    ],
)
def test_story_updates_reach_their_decorators(decorator, envelope, check):
    app = oxigram.Client("t_story_updates", api_id=1, api_hash="h", workers=1)
    seen = []

    @getattr(app, decorator)()
    async def callback(client, update):
        seen.append(update)

    process(app, envelope)
    (update,) = seen
    assert check(update)


def test_shims_have_no_story_update_handlers():
    import hydrogram
    import pyrogram

    for module in (pyrogram, hydrogram):
        for name in ("StoriesReadHandler", "StoryReactionHandler", "StealthModeHandler"):
            assert not hasattr(module.handlers, name)
