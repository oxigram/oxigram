from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..client import Client


class InlineQuery:
    """A user typing ``@botname query`` in any chat (Pyrogram-compatible subset)."""

    def __init__(
        self,
        id: int | None = None,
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
        cache_time: int = 5,
        is_personal: bool = False,
        next_offset: str | None = None,
        switch_pm_text: str | None = None,
        switch_pm_parameter: str | None = None,
        *args: Any,
        **kwargs: Any,
    ) -> bool:
        """Answer this inline query with a list of results."""
        await self.client.answer_inline_query(
            query_id=self.id or 0,
            results=results,
            cache_time=cache_time,
            is_personal=is_personal,
            next_offset=next_offset,
            switch_pm_text=switch_pm_text,
            switch_pm_parameter=switch_pm_parameter,
        )
        return True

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

    def _to_result_dict(self, parse_mode: Any | None = None) -> dict[str, Any]:
        content = self.input_message_content or {}
        if isinstance(content, InputTextMessageContent):
            content = {
                "message_text": content.message_text,
                "parse_mode": content.parse_mode or parse_mode,
                "disable_web_page_preview": content.disable_web_page_preview,
            }
        elif not isinstance(content, dict):
            content = {"message_text": str(content), "parse_mode": parse_mode}

        result: dict[str, Any] = {
            "title": self.title or "",
            "message_text": content.get("message_text") or "",
            "parse_mode": _parse_mode_string(content.get("parse_mode") or parse_mode),
        }
        if self.description is not None:
            result["description"] = self.description
        if self.id is not None:
            result["id"] = self.id
        return result


class InputTextMessageContent:
    """The plain-text message an article result sends."""

    def __init__(
        self,
        message_text: str | None = None,
        parse_mode: Any | None = None,
        disable_web_page_preview: bool | None = None,
        **_extra: Any,
    ) -> None:
        self.message_text = message_text
        self.parse_mode = parse_mode
        self.disable_web_page_preview = disable_web_page_preview
        self.__dict__.update(_extra)


def _parse_mode_string(mode: Any) -> str | None:
    """Map a ParseMode-ish value to the native strings, or None for plain text."""
    if mode is None:
        return None
    value = mode.value if hasattr(mode, "value") else mode
    if value in ("html", "HTML"):
        return "html"
    if value in ("markdown", "Markdown", "default", "Default"):
        return "markdown"
    return "none"
