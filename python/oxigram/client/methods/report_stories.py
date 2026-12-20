"""`Client.report_stories` — report stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import ReportResult

if TYPE_CHECKING:
    from .. import Client


async def report_stories(
    self: Client,
    chat_id: int | str,
    story_ids: int | Iterable[int],
    option: bytes = b"",
    message: str = "",
) -> ReportResult:
    """Report stories, one step at a time.

    The first call, with no ``option``, answers with the reasons to choose
    from. Call again with the chosen
    :attr:`~oxigram.types.ReportOption.option`, and with a ``message`` when
    Telegram asks for a comment, until the result's ``type`` is
    ``"reported"``.

    Args:
        chat_id: The user or channel that posted the stories: a numeric chat
            id or a username (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to report.
        option: The reason chosen from the previous answer's ``options``, or
            the ``option`` it asked a comment for. Empty for the first call.
        message: The comment, when the previous answer's ``type`` is
            ``"add_comment"``.

    Returns:
        Telegram's answer: reasons to choose from (``"choose_option"``), a
        request for a comment (``"add_comment"``), or ``"reported"`` when done.

    Example:
        ```python
        result = await app.report_stories("username", story_id)
        while result.type == "choose_option":
            result = await app.report_stories(
                "username", story_id, option=result.options[0].option
            )
        if result.type == "add_comment":
            result = await app.report_stories(
                "username", story_id, option=result.option, message="Spam"
            )
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().report_stories, resolved, ids, option, message
    )
    return ReportResult._parse(payload)
