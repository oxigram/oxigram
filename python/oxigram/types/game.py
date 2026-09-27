"""Game message media.

Pyrogram's ``Game`` — built from the native schema dicts, the fields
Pyrogram's ``Game._parse`` sets: the game's identity and texts, its cover
``Photo`` and its MP4 as an ``Animation``.
"""

from __future__ import annotations

from typing import Any

from .media import Animation
from .photo import Photo


class Game:
    """A game.

    Use BotFather to create and edit games, their short names act as unique
    identifiers.

    Parameters:
        id (``int``):
            Unique identifier of the game.

        title (``str``):
            Title of the game.

        short_name (``str``):
            Unique short name of the game.

        description (``str``):
            Description of the game.

        photo (:obj:`~oxigram.types.Photo`):
            Photo that will be displayed in the game message in chats.

        animation (:obj:`~oxigram.types.Animation`, *optional*):
            Animation that will be displayed in the game message in chats.
            Upload via BotFather.
    """

    def __init__(
        self,
        *,
        id: int | None = None,
        title: str | None = None,
        short_name: str | None = None,
        description: str | None = None,
        photo: Photo | dict[str, Any] | None = None,
        animation: Animation | dict[str, Any] | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.title = title
        self.short_name = short_name
        self.description = description
        self.photo: Photo | None = (
            photo if isinstance(photo, Photo) or photo is None else Photo(**photo)
        )
        self.animation: Animation | None = (
            animation
            if isinstance(animation, Animation) or animation is None
            else Animation(**animation)
        )

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Game | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "short_name": self.short_name,
            "description": self.description,
            "photo": self.photo.json() if self.photo else None,
            "animation": self.animation.json() if self.animation else None,
        }

    def __repr__(self) -> str:
        return f"Game(id={self.id!r}, short_name={self.short_name!r})"


__all__ = ["Game"]
