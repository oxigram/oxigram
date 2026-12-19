from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatType
from .update import Update

if TYPE_CHECKING:
    from ..client import Client
    from .location import Location
    from .user import User


class InlineQuery(Update):
    """A user typing ``@botname query`` in any chat (Pyrogram-compatible subset)."""

    def __init__(
        self,
        id: str | None = None,
        from_user: Any | None = None,
        query: str | None = None,
        offset: str | None = None,
        chat_type: str | ChatType | None = None,
        location: Location | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.from_user = from_user
        self.query = query
        self.offset = offset
        self.chat_type: ChatType | None = ChatType(chat_type) if chat_type else None
        self.location = location
        self._client: Client | None = None
        self.__dict__.update(_extra)

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> InlineQuery:
        from .location import Location
        from .user import User

        self = cls(
            id=data.get("id"),
            from_user=User._parse(client, data.get("from_user")),
            query=data.get("query"),
            offset=data.get("offset"),
            chat_type=data.get("chat_type"),
            location=Location._from_dict(data.get("location")),
        )
        self._client = client
        return self

    @property
    def client(self) -> Client:
        if self._client is None:
            raise ConnectionError("this InlineQuery is not bound to a client")
        return self._client

    async def answer(
        self,
        results: list[Any],
        cache_time: int = 300,
        is_gallery: bool = False,
        is_personal: bool = False,
        next_offset: str = "",
        switch_pm_text: str = "",
        switch_pm_parameter: str = "",
    ) -> bool:
        """Answer this inline query with a list of results."""
        if self.id is None:
            raise ValueError("this inline query has no id; it cannot be answered")
        return await self.client.answer_inline_query(
            inline_query_id=self.id,
            results=results,
            cache_time=cache_time,
            is_gallery=is_gallery,
            is_personal=is_personal,
            next_offset=next_offset,
            switch_pm_text=switch_pm_text,
            switch_pm_parameter=switch_pm_parameter,
        )

    def __repr__(self) -> str:
        return f"InlineQuery(id={self.id!r}, query={self.query!r})"


class ChosenInlineResult(Update):
    """An inline result a user picked and sent (needs inline feedback turned
    on with @BotFather)."""

    def __init__(
        self,
        *,
        result_id: str,
        from_user: User,
        query: str,
        location: Location | None = None,
        inline_message_id: str | None = None,
        client: Client | None = None,
    ) -> None:
        self.result_id = result_id
        self.from_user = from_user
        self.query = query
        self.location = location
        self.inline_message_id = inline_message_id
        self._client = client

    @classmethod
    def _parse(cls, client: Client, data: dict[str, Any]) -> ChosenInlineResult:
        from .location import Location
        from .user import User

        return cls(
            result_id=data["result_id"],
            from_user=User._parse(client, data["from_user"]) or User(),
            query=data.get("query") or "",
            location=Location._from_dict(data.get("location")),
            inline_message_id=data.get("inline_message_id"),
            client=client,
        )

    def __repr__(self) -> str:
        return f"ChosenInlineResult(result_id={self.result_id!r}, query={self.query!r})"
