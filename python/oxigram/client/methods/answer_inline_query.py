"""`Client.answer_inline_query` — answer an inline query."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InlineQueryResult, InlineQueryResultsButton
    from .. import Client


async def answer_inline_query(
    self: Client,
    inline_query_id: str,
    results: list[InlineQueryResult],
    cache_time: int = 300,
    is_gallery: bool = False,
    is_personal: bool = False,
    next_offset: str = "",
    switch_pm_text: str = "",
    switch_pm_parameter: str = "",
    *,
    button: InlineQueryResultsButton | None = None,
) -> bool:
    """Answer an inline query with a list of results.

    For bots. The user picks one of the results and their app sends it to the
    chat they're typing in.

    Args:
        inline_query_id: The id of the inline query to answer, from
            :attr:`~oxigram.types.InlineQuery.id`.
        results: The results to show, up to 50: any of the ``InlineQueryResult*``
            types, such as :class:`~oxigram.types.InlineQueryResultArticle` or
            :class:`~oxigram.types.InlineQueryResultPhoto`.
        cache_time: How many seconds Telegram may cache these results and serve
            them again for the same query.
        is_gallery: Show the results as a grid of media instead of a vertical
            list.
        is_personal: Cache the results only for the user who sent the query,
            instead of for everyone who sends the same query.
        next_offset: The offset the user's app sends back, in
            :attr:`~oxigram.types.InlineQuery.offset`, when the user scrolls for
            more results. Empty, the default, means there are no more results.
        switch_pm_text: The text of a button shown above the results that opens
            a private chat with the bot and sends it ``/start`` with
            ``switch_pm_parameter``. The button is shown only when both are given.
        switch_pm_parameter: The parameter the ``/start`` message carries when
            the ``switch_pm_text`` button is pressed.
        button: A button shown above the results, which opens a Web App or a
            private chat with the bot: the newer form of ``switch_pm_text``
            and ``switch_pm_parameter``, which can't be given with it. New in
            oxigram, past Pyrogram 2.0.106.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``button`` is given with ``switch_pm_text`` or
            ``switch_pm_parameter``, or names neither a Web App nor a start
            parameter.

    Example:
        ```python
        from oxigram.types import InlineQueryResultArticle, InputTextMessageContent

        @app.on_inline_query()
        async def on_inline(client, inline_query):
            await client.answer_inline_query(
                inline_query.id,
                [
                    InlineQueryResultArticle(
                        "Say hello",
                        InputTextMessageContent(f"Hello, {inline_query.query}!"),
                    )
                ],
                cache_time=60,
            )
        ```
    """
    webview: dict[str, str] = {}
    if button is not None:
        if switch_pm_text or switch_pm_parameter:
            raise ValueError("pass either button or switch_pm_text and switch_pm_parameter")
        if button.web_app is not None:
            webview = {"switch_webview_text": button.text, "switch_webview_url": button.web_app.url}
        elif button.start_parameter:
            switch_pm_text, switch_pm_parameter = button.text, button.start_parameter
        else:
            raise ValueError("an InlineQueryResultsButton needs a web_app or a start_parameter")
    payload = [await result._write(self) for result in results]
    await self._call(
        self._require_client().answer_inline_query,
        int(inline_query_id),
        payload,
        cache_time,
        is_gallery,
        is_personal,
        next_offset or None,
        switch_pm_text or None,
        switch_pm_parameter or None,
        **webview,
    )
    return True
