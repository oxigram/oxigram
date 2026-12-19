"""What Pyrogram 2.0.106 knew, for clients that must keep its behavior.

The ``pyrogram`` and ``hydrogram`` shims' `Client` sets ``_legacy`` (see
`client/legacy.py`); code that would show such a client something
Pyrogram never did checks it against the sets here. oxigram's own enums
grow past them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .enums import MessageMediaType, MessageServiceType

if TYPE_CHECKING:
    from .client import Client

PYROGRAM_SERVICE_TYPES = frozenset(
    {
        MessageServiceType.NEW_CHAT_MEMBERS,
        MessageServiceType.LEFT_CHAT_MEMBERS,
        MessageServiceType.NEW_CHAT_TITLE,
        MessageServiceType.NEW_CHAT_PHOTO,
        MessageServiceType.DELETE_CHAT_PHOTO,
        MessageServiceType.GROUP_CHAT_CREATED,
        MessageServiceType.CHANNEL_CHAT_CREATED,
        MessageServiceType.MIGRATE_TO_CHAT_ID,
        MessageServiceType.MIGRATE_FROM_CHAT_ID,
        MessageServiceType.PINNED_MESSAGE,
        MessageServiceType.GAME_HIGH_SCORE,
        MessageServiceType.VIDEO_CHAT_STARTED,
        MessageServiceType.VIDEO_CHAT_ENDED,
        MessageServiceType.VIDEO_CHAT_SCHEDULED,
        MessageServiceType.VIDEO_CHAT_MEMBERS_INVITED,
        MessageServiceType.WEB_APP_DATA,
    }
)

PYROGRAM_MEDIA_TYPES = frozenset(
    {
        MessageMediaType.AUDIO,
        MessageMediaType.DOCUMENT,
        MessageMediaType.PHOTO,
        MessageMediaType.STICKER,
        MessageMediaType.VIDEO,
        MessageMediaType.ANIMATION,
        MessageMediaType.VOICE,
        MessageMediaType.VIDEO_NOTE,
        MessageMediaType.CONTACT,
        MessageMediaType.LOCATION,
        MessageMediaType.VENUE,
        MessageMediaType.POLL,
        MessageMediaType.WEB_PAGE,
        MessageMediaType.DICE,
        MessageMediaType.GAME,
    }
)


def is_legacy(client: Client | Any | None) -> bool:
    """Whether ``client`` keeps Pyrogram 2.0.106's behavior."""
    return bool(getattr(client, "_legacy", False))
