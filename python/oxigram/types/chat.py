from __future__ import annotations

from typing import Any, Dict, Optional

from ..enums import ChatType


class Chat:
    """A chat (private conversation, basic group, supergroup or channel)."""

    def __init__(
        self,
        id: Optional[int] = None,
        type: Optional[str] = None,
        title: Optional[str] = None,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.type: Optional[ChatType] = ChatType(type) if type is not None else None
        self.title = title
        self.username = username
        self.first_name = first_name
        self.last_name = last_name

    @classmethod
    def _from_dict(cls, data: Optional[Dict[str, Any]]) -> Optional[Chat]:
        if data is None:
            return None
        return cls(**data)

    @property
    def name(self) -> str:
        if self.type in (ChatType.PRIVATE, ChatType.BOT):
            if not self.first_name:
                return self.last_name or ""
            if self.last_name:
                return f"{self.first_name} {self.last_name}"
            return self.first_name
        return self.title or ""

    def __repr__(self) -> str:
        return f"Chat(id={self.id!r}, type={self.type!r}, title={self.title!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Chat) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
