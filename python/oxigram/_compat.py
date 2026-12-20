"""What Pyrogram 2.0.106 knew, for clients that must keep its behavior.

The ``pyrogram`` and ``hydrogram`` shims' `Client` sets ``_legacy`` (see
`client/legacy.py`); code that would show such a client something
Pyrogram never did checks it against the sets here. oxigram's own enums
grow past them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .enums import MessageEntityType, MessageMediaType, MessageServiceType

if TYPE_CHECKING:
    from .client import Client
    from .types import MessageEntity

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


# Entity kinds Pyrogram did not know, and what a shim client sees instead
# (``None``: no entity, its text plain).
LEGACY_ENTITY_TYPES: dict[MessageEntityType, MessageEntityType | None] = {
    MessageEntityType.EXPANDABLE_BLOCKQUOTE: MessageEntityType.BLOCKQUOTE,
    MessageEntityType.DATE_TIME: None,
    MessageEntityType.TON_ADDRESS: None,
}


def legacy_entities(
    client: Client | Any | None, entities: list[MessageEntity] | None
) -> list[MessageEntity] | None:
    """``entities`` as ``client`` sees them: unchanged, or for a shim client
    with the kinds Pyrogram did not know replaced or dropped."""
    if not entities or not is_legacy(client):
        return entities
    kept = []
    for entity in entities:
        kind = entity.type
        if isinstance(kind, MessageEntityType) and kind in LEGACY_ENTITY_TYPES:
            replacement = LEGACY_ENTITY_TYPES[kind]
            if replacement is None:
                continue
            entity.type = replacement
        kept.append(entity)
    return kept or None


def is_legacy(client: Client | Any | None) -> bool:
    """Whether ``client`` keeps Pyrogram 2.0.106's behavior."""
    return bool(getattr(client, "_legacy", False))
