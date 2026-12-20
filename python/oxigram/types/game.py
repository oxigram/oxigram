"""Game message media: the game's identity and texts, its cover photo and animation."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .media import Animation
from .photo import Photo


class Game(FromDict):
    """A bot's HTML5 game, as a game message shows it (``Message.game``).

    Games are created and edited with BotFather, and a game's short name
    identifies it. Bots send one with :meth:`Client.send_game`.

    Attributes:
        id (int): The game's id.
        title (str): The game's title.
        short_name (str): The game's short name, unique for its bot.
        description (str): The game's description.
        photo (Photo): The cover photo the game message shows.
        animation (Animation): An animation the game message shows, if the
            game has one.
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

    def json(self) -> dict[str, Any]:
        """This game as a plain dict.

        Returns:
            A dict with every attribute, ``photo`` and ``animation`` as dicts
            too.
        """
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
