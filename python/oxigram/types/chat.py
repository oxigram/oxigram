from ..enums import ChatType


class Chat:
    """A chat (private conversation, basic group, supergroup or channel)."""

    def __init__(self, id=None, type=None, title=None, username=None,
                 first_name=None, last_name=None, **_extra):
        self.id = id
        self.type = ChatType(type) if type is not None else None
        self.title = title
        self.username = username
        self.first_name = first_name
        self.last_name = last_name

    @classmethod
    def _from_dict(cls, data):
        if data is None:
            return None
        return cls(**data)

    @property
    def name(self):
        if self.type in (ChatType.PRIVATE, ChatType.BOT):
            if not self.first_name:
                return self.last_name or ""
            if self.last_name:
                return f"{self.first_name} {self.last_name}"
            return self.first_name
        return self.title or ""

    def __repr__(self):
        return f"Chat(id={self.id!r}, type={self.type!r}, title={self.title!r})"

    def __eq__(self, other):
        return isinstance(other, Chat) and self.id == other.id

    def __hash__(self):
        return hash(self.id)
