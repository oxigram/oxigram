"""`Client.set_my_settings` — change the bot's settings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client

_CALLBACK_QUERY_MODES = ("default", "auto", "inline")
_FEEDBACK_SHARE_DENOMINATORS = (0, 1, 10, 100, 1000)


async def set_my_settings(
    self: Client,
    *,
    supports_inline_queries: bool | None = None,
    inline_query_placeholder: str | None = None,
    needs_inline_query_location: bool | None = None,
    inline_feedback_share_denominator: int | None = None,
    can_join_groups: bool | None = None,
    can_read_all_group_messages: bool | None = None,
    can_connect_to_business: bool | None = None,
    can_manage_bots: bool | None = None,
    supports_guest_queries: bool | None = None,
    supports_join_request_queries: bool | None = None,
    has_topics_enabled: bool | None = None,
    allows_users_to_create_topics: bool | None = None,
    has_topic_sidebar: bool | None = None,
    can_communicate_with_bots: bool | None = None,
    callback_query_mode: str | None = None,
) -> bool:
    """Change the bot's settings, as @BotFather does.

    Only the settings passed change; the others stay as they are. Read them
    back from the :class:`~oxigram.types.User` that :meth:`Client.get_me`
    returns. Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        supports_inline_queries: ``True`` turns inline mode on, ``False``
            turns it off.
        inline_query_placeholder: The placeholder shown in the input field
            after the bot's username in inline mode. An empty string brings
            back the default one.
        needs_inline_query_location: ``True`` asks for the user's location
            with every inline query, ``False`` stops asking.
        inline_feedback_share_denominator: Receive 1 out of this many chosen
            inline results (:class:`~oxigram.types.ChosenInlineResult`): 1,
            10, 100 or 1000. 0 stops receiving them.
        can_join_groups: ``True`` lets the bot be added to groups, ``False``
            stops it.
        can_read_all_group_messages: ``True`` turns privacy mode off, so the
            bot gets every message in groups; ``False`` turns it on.
        can_connect_to_business: ``True`` lets users connect the bot to
            their Telegram Business account to manage it, ``False`` stops it.
        can_manage_bots: ``True`` lets other bots be created for the bot to
            control, ``False`` stops it.
        supports_guest_queries: ``True`` lets users summon the bot in chats
            it isn't a member of, ``False`` stops it.
        supports_join_request_queries: ``True`` lets the bot be assigned to
            process a chat's join requests, ``False`` stops it.
        has_topics_enabled: ``True`` turns forum topics on in private chats
            with the bot, ``False`` turns them off.
        allows_users_to_create_topics: ``True`` lets users create and delete
            topics in private chats with the bot, ``False`` stops them.
        has_topic_sidebar: ``True`` shows the topics of private chats with
            the bot in a sidebar, ``False`` stops it.
        can_communicate_with_bots: ``True`` lets the bot talk with other bots
            in groups, private chats and through business accounts, ``False``
            stops it.
        callback_query_mode: How the bot receives callback queries from
            buttons on the messages it sent: ``"default"`` (with the
            message), ``"auto"`` (with ``inline_message_id`` instead when the
            bot can't see the message) or ``"inline"`` (always with
            ``inline_message_id``).

    Returns:
        ``True`` on success.

    Raises:
        ValueError: ``callback_query_mode`` or
            ``inline_feedback_share_denominator`` is not one of the values
            above.

    Example:
        ```python
        await app.set_my_settings(
            supports_inline_queries=True,
            inline_query_placeholder="Search songs…",
            has_topic_sidebar=True,
        )
        ```
    """
    if callback_query_mode is not None and callback_query_mode not in _CALLBACK_QUERY_MODES:
        raise ValueError(
            f"callback_query_mode must be one of {', '.join(_CALLBACK_QUERY_MODES)},"
            f" not {callback_query_mode!r}"
        )
    if (
        inline_feedback_share_denominator is not None
        and inline_feedback_share_denominator not in _FEEDBACK_SHARE_DENOMINATORS
    ):
        raise ValueError(
            "inline_feedback_share_denominator must be 0, 1, 10, 100 or 1000,"
            f" not {inline_feedback_share_denominator!r}"
        )
    given: dict[str, Any] = {
        "supports_inline_queries": supports_inline_queries,
        "inline_query_placeholder": inline_query_placeholder,
        "needs_inline_query_location": needs_inline_query_location,
        "inline_feedback_share_denominator": inline_feedback_share_denominator,
        "can_join_groups": can_join_groups,
        "can_read_all_group_messages": can_read_all_group_messages,
        "can_connect_to_business": can_connect_to_business,
        "can_manage_bots": can_manage_bots,
        "supports_guest_queries": supports_guest_queries,
        "supports_join_request_queries": supports_join_request_queries,
        "has_topics_enabled": has_topics_enabled,
        "allows_users_to_create_topics": allows_users_to_create_topics,
        "has_topic_sidebar": has_topic_sidebar,
        "can_communicate_with_bots": can_communicate_with_bots,
        "callback_query_mode": callback_query_mode,
    }
    settings = {key: value for key, value in given.items() if value is not None}
    return bool(await self._call(self._require_client().set_bot_settings, settings))
