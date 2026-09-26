from ..enums import ChatType


class User:
    """A Telegram user (Pyrogram-compatible subset)."""

    def __init__(
        self,
        id=None,
        is_bot=None,
        first_name=None,
        last_name=None,
        username=None,
        is_self=None,
        **_extra,
    ):
        self.id = id
        self.is_bot = is_bot
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.is_self = bool(is_self)

    @classmethod
    def _from_dict(cls, data):
        if data is None:
            return None
        return cls(**data)

    @property
    def name(self):
        """The user's display name (first + last), like Pyrogram's ``User.name``."""
        if not self.first_name:
            return self.last_name or ""
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    def __repr__(self):
        return f"User(id={self.id!r}, first_name={self.first_name!r}, username={self.username!r})"

    def __eq__(self, other):
        return isinstance(other, User) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


def chat_type_of(user: User):
    """The ChatType a private chat with this user would have (Pyrogram semantics)."""
    return ChatType.BOT if user.is_bot else ChatType.PRIVATE
