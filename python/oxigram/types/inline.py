from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatType
from .update import Update

if TYPE_CHECKING:
    from ..client import Client
    from .inline_results import InlineQueryResultsButton
    from .location import Location
    from .user import User


class InlineQuery(Update):
    """An inline query: a user typing ``@botname query`` in a chat.

    Bots receive these through :meth:`Client.on_inline_query` handlers and
    answer them with :meth:`answer`. It holds the subset of Pyrogram's
    fields that oxigram fills.

    Attributes:
        id (str): The query's id, which answering it needs.
        from_user (User): The user who typed the query.
        query (str): The text typed after the bot's username; may be empty.
        offset (str): Where to continue the results from: the
            ``next_offset`` the bot gave in its previous answer to this
            query, or empty for the first page.
        chat_type (ChatType): The kind of chat the query was typed in, when
            Telegram tells; ``None`` otherwise.
        location (Location): The user's location, for bots that ask for it;
            ``None`` otherwise.
    """

    def __init__(
        self,
        id: str | None = None,
        from_user: Any | None = None,
        query: str | None = None,
        offset: str | None = None,
        chat_type: str | ChatType | None = None,
        location: Location | None = None,
        *,
        client: Client | None = None,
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
        if client is not None:
            self.bind(client)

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
        """The client that received this query; raises ``ConnectionError`` when there is none."""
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
        *,
        button: InlineQueryResultsButton | None = None,
    ) -> bool:
        """Answer this inline query with a list of results.

        A shortcut for :meth:`Client.answer_inline_query` with
        ``inline_query_id`` filled in.

        Args:
            results: The results to show, up to 50: any of the
                ``InlineQueryResult*`` types.
            cache_time: How many seconds Telegram may cache the results and
                serve them again for the same query.
            is_gallery: Show the results as a grid of media instead of a
                vertical list.
            is_personal: Cache the results for this user only, instead of
                for everyone who sends the same query.
            next_offset: The ``offset`` the next query from this user carries
                when they scroll for more results. Empty, the default, means
                there are no more.
            switch_pm_text: Show a button above the results with this text,
                which opens a private chat with the bot.
            switch_pm_parameter: The parameter of the ``/start`` command that
                button sends.
            button: A button shown above the results, which opens a Web App
                or a private chat with the bot, in place of
                ``switch_pm_text`` and ``switch_pm_parameter``. New in
                oxigram, past Pyrogram 2.0.106.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When the query has no ``id``, or ``button`` is given
                with ``switch_pm_text`` or ``switch_pm_parameter``.

        Example:
            ```python
            from oxigram.types import InlineQueryResultArticle, InputTextMessageContent

            @app.on_inline_query()
            async def inline(client, inline_query):
                await inline_query.answer(
                    [
                        InlineQueryResultArticle(
                            title="Echo",
                            input_message_content=InputTextMessageContent(inline_query.query),
                        )
                    ],
                    cache_time=1,
                )
            ```
        """
        if self.id is None:
            raise ValueError("this inline query has no id; it cannot be answered")
        # only a button reaches the client as a keyword: Pyrogram's call is kept as is
        extra: dict[str, Any] = {} if button is None else {"button": button}
        return await self.client.answer_inline_query(
            inline_query_id=self.id,
            results=results,
            cache_time=cache_time,
            is_gallery=is_gallery,
            is_personal=is_personal,
            next_offset=next_offset,
            switch_pm_text=switch_pm_text,
            switch_pm_parameter=switch_pm_parameter,
            **extra,
        )

    def __repr__(self) -> str:
        return f"InlineQuery(id={self.id!r}, query={self.query!r})"


class ChosenInlineResult(Update):
    """An inline result a user picked and sent.

    Bots receive these through :meth:`Client.on_chosen_inline_result`
    handlers, only once inline feedback is turned on with @BotFather.

    Attributes:
        result_id (str): The ``id`` of the result the user picked.
        from_user (User): The user who picked it.
        query (str): The query the user had typed.
        location (Location): The user's location, for bots that ask for it;
            ``None`` otherwise.
        inline_message_id (str): The id of the sent message, for editing it
            later; ``None`` unless the result carried an inline keyboard.
    """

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
