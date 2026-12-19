from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ParseMode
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
        **_extra: Any,
    ) -> None:
        self.id = id
        self.from_user = from_user
        self.query = query
        self.offset = offset
        self._client: Client | None = None
        self.__dict__.update(_extra)

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> InlineQuery:
        from .user import User

        self = cls(
            id=data.get("id"),
            from_user=User._from_dict(data.get("from_user")),
            query=data.get("query"),
            offset=data.get("offset"),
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


class InlineQueryResultArticle:
    """An article inline result: title, description and the message it sends."""

    def __init__(
        self,
        title: str | None = None,
        description: str | None = None,
        input_message_content: Any | None = None,
        id: str | None = None,
        thumb_url: str | None = None,
        **_extra: Any,
    ) -> None:
        self.title = title
        self.description = description
        self.input_message_content = input_message_content
        self.id = id
        self.thumb_url = thumb_url
        self.__dict__.update(_extra)

    def _to_result_dict(self) -> tuple[dict[str, Any], Any]:
        """The native result dict (text not yet parsed) and its parse mode."""
        content = self.input_message_content or {}
        if isinstance(content, InputTextMessageContent):
            content = {
                "message_text": content.message_text,
                "parse_mode": content.parse_mode,
                "disable_web_page_preview": content.disable_web_page_preview,
            }
        elif not isinstance(content, dict):
            content = {"message_text": str(content)}

        result: dict[str, Any] = {
            "title": self.title or "",
            "message_text": content.get("message_text") or "",
            "no_webpage": bool(content.get("disable_web_page_preview")),
        }
        if self.description is not None:
            result["description"] = self.description
        if self.id is not None:
            result["id"] = self.id
        return result, content.get("parse_mode")


class InputTextMessageContent:
    """The plain-text message an article result sends."""

    def __init__(
        self,
        message_text: str | None = None,
        parse_mode: ParseMode | None = None,
        disable_web_page_preview: bool | None = None,
        **_extra: Any,
    ) -> None:
        self.message_text = message_text
        self.parse_mode = parse_mode
        self.disable_web_page_preview = disable_web_page_preview
        self.__dict__.update(_extra)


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
            from_user=User._from_dict(data["from_user"]) or User(),
            query=data.get("query") or "",
            location=Location._from_dict(data.get("location")),
            inline_message_id=data.get("inline_message_id"),
            client=client,
        )

    def __repr__(self) -> str:
        return f"ChosenInlineResult(result_id={self.result_id!r}, query={self.query!r})"
