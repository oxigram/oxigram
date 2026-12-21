"""The Pyrogram-compatible high-level client.

`Client` is assembled here: `base.ClientBase` contributes the shared state
and plumbing, and every API method is attached from `methods/`, one file
per method (see the `methods` package docstring).
"""

from __future__ import annotations

import contextlib
from typing import Any

from ..handlers import (
    BusinessConnectionHandler,
    BusinessMessageHandler,
    CallbackQueryHandler,
    ChatBoostHandler,
    ChatJoinRequestHandler,
    ChatMemberUpdatedHandler,
    ChosenInlineResultHandler,
    DeletedBusinessMessagesHandler,
    DeletedMessagesHandler,
    EditedBusinessMessageHandler,
    EditedMessageHandler,
    GuestMessageHandler,
    InlineQueryHandler,
    ManagedBotHandler,
    MessageHandler,
    MessageReactionCountUpdatedHandler,
    MessageReactionUpdatedHandler,
    PollAnswerHandler,
    PollHandler,
    PreCheckoutQueryHandler,
    ProfileWidgetQueryHandler,
    PurchasedPaidMediaHandler,
    RemovedChatBoostHandler,
    SharedWidgetQueryHandler,
    ShippingQueryHandler,
    StealthModeHandler,
    StoppedMessageGenerationHandler,
    StoriesReadHandler,
    StoryHandler,
    StoryReactionHandler,
    SubscriptionHandler,
    UserStatusHandler,
    WidgetQueryHandler,
)
from ..sync import resolve
from .base import WORKERS, ClientBase, ainput, compose, idle, random_id
from .decorators import _DisconnectHybridDecorator, _HybridDecorator, _RawHybridDecorator
from .methods.accept_terms_of_service import accept_terms_of_service
from .methods.activate_stealth_mode import activate_stealth_mode
from .methods.add_chat_members import add_chat_members
from .methods.add_checklist_tasks import add_checklist_tasks
from .methods.add_contact import add_contact
from .methods.add_sticker_to_set import add_sticker_to_set
from .methods.answer_callback_query import answer_callback_query
from .methods.answer_chat_join_request_query import answer_chat_join_request_query
from .methods.answer_guest_query import answer_guest_query
from .methods.answer_inline_query import answer_inline_query
from .methods.answer_pre_checkout_query import answer_pre_checkout_query
from .methods.answer_shipping_query import answer_shipping_query
from .methods.answer_web_app_query import answer_web_app_query
from .methods.answer_widget_query import answer_widget_query
from .methods.apply_boost import apply_boost
from .methods.approve_all_chat_join_requests import approve_all_chat_join_requests
from .methods.approve_chat_join_request import approve_chat_join_request
from .methods.approve_suggested_post import approve_suggested_post
from .methods.archive_chats import archive_chats
from .methods.authorize import _authorize
from .methods.ban_chat_member import ban_chat_member
from .methods.block_user import block_user
from .methods.can_send_story import can_send_story
from .methods.change_cloud_password import change_cloud_password
from .methods.check_folder_invite_link import check_folder_invite_link
from .methods.check_password import check_password
from .methods.close_forum_topic import close_forum_topic
from .methods.connect import connect
from .methods.connect_bot import connect_bot
from .methods.convert_gift_to_stars import convert_gift_to_stars
from .methods.copy_media_group import copy_media_group
from .methods.copy_message import copy_message
from .methods.copy_messages import copy_messages
from .methods.create_channel import create_channel
from .methods.create_chat_invite_link import create_chat_invite_link
from .methods.create_chat_subscription_invite_link import create_chat_subscription_invite_link
from .methods.create_folder import create_folder
from .methods.create_folder_invite_link import create_folder_invite_link
from .methods.create_forum_topic import create_forum_topic
from .methods.create_group import create_group
from .methods.create_invoice_link import create_invoice_link
from .methods.create_new_sticker_set import create_new_sticker_set
from .methods.create_story_album import create_story_album
from .methods.create_supergroup import create_supergroup
from .methods.decline_all_chat_join_requests import decline_all_chat_join_requests
from .methods.decline_chat_join_request import decline_chat_join_request
from .methods.decline_suggested_post import decline_suggested_post
from .methods.delete_all_message_reactions import delete_all_message_reactions
from .methods.delete_bot_commands import delete_bot_commands
from .methods.delete_business_account_gift import delete_business_account_gift
from .methods.delete_business_messages import delete_business_messages
from .methods.delete_channel import delete_channel
from .methods.delete_chat_admin_invite_links import delete_chat_admin_invite_links
from .methods.delete_chat_invite_link import delete_chat_invite_link
from .methods.delete_chat_photo import delete_chat_photo
from .methods.delete_chat_sticker_set import delete_chat_sticker_set
from .methods.delete_contacts import delete_contacts
from .methods.delete_ephemeral_message import delete_ephemeral_message
from .methods.delete_folder import delete_folder
from .methods.delete_folder_invite_link import delete_folder_invite_link
from .methods.delete_forum_topic import delete_forum_topic
from .methods.delete_message_reaction import delete_message_reaction
from .methods.delete_messages import delete_messages
from .methods.delete_profile_photos import delete_profile_photos
from .methods.delete_quick_reply import delete_quick_reply
from .methods.delete_saved_history import delete_saved_history
from .methods.delete_sticker_from_set import delete_sticker_from_set
from .methods.delete_sticker_set import delete_sticker_set
from .methods.delete_stories import delete_stories
from .methods.delete_story import delete_story
from .methods.delete_story_album import delete_story_album
from .methods.delete_supergroup import delete_supergroup
from .methods.delete_user_history import delete_user_history
from .methods.disconnect import disconnect
from .methods.disconnect_bot import disconnect_bot
from .methods.download_media import download_media
from .methods.edit_chat_invite_link import edit_chat_invite_link
from .methods.edit_chat_subscription_invite_link import edit_chat_subscription_invite_link
from .methods.edit_ephemeral_message_caption import edit_ephemeral_message_caption
from .methods.edit_ephemeral_message_media import edit_ephemeral_message_media
from .methods.edit_ephemeral_message_reply_markup import edit_ephemeral_message_reply_markup
from .methods.edit_ephemeral_message_text import edit_ephemeral_message_text
from .methods.edit_folder import edit_folder
from .methods.edit_folder_invite_link import edit_folder_invite_link
from .methods.edit_forum_topic import edit_forum_topic
from .methods.edit_inline_caption import edit_inline_caption
from .methods.edit_inline_media import edit_inline_media
from .methods.edit_inline_reply_markup import edit_inline_reply_markup
from .methods.edit_inline_text import edit_inline_text
from .methods.edit_message_caption import edit_message_caption
from .methods.edit_message_checklist import edit_message_checklist
from .methods.edit_message_live_location import edit_message_live_location
from .methods.edit_message_media import edit_message_media
from .methods.edit_message_reply_markup import edit_message_reply_markup
from .methods.edit_message_text import edit_message_text
from .methods.edit_message_widget_data import edit_message_widget_data
from .methods.edit_shared_widget_data import edit_shared_widget_data
from .methods.edit_star_subscription import edit_star_subscription
from .methods.edit_story import edit_story
from .methods.edit_story_album import edit_story_album
from .methods.edit_user_star_subscription import edit_user_star_subscription
from .methods.enable_cloud_password import enable_cloud_password
from .methods.export_chat_invite_link import export_chat_invite_link
from .methods.export_session_string import export_session_string
from .methods.export_story_link import export_story_link
from .methods.forward_messages import forward_messages
from .methods.forward_story import forward_story
from .methods.get_album_stories import get_album_stories
from .methods.get_all_stories import get_all_stories
from .methods.get_available_gifts import get_available_gifts
from .methods.get_available_reactions import get_available_reactions
from .methods.get_birthdays import get_birthdays
from .methods.get_boosts import get_boosts
from .methods.get_boosts_status import get_boosts_status
from .methods.get_bot_commands import get_bot_commands
from .methods.get_bot_default_privileges import get_bot_default_privileges
from .methods.get_business_account_gifts import get_business_account_gifts
from .methods.get_business_account_star_balance import get_business_account_star_balance
from .methods.get_business_connection import get_business_connection
from .methods.get_chat import get_chat
from .methods.get_chat_admin_invite_links import get_chat_admin_invite_links
from .methods.get_chat_admin_invite_links_count import get_chat_admin_invite_links_count
from .methods.get_chat_admins_with_invite_links import get_chat_admins_with_invite_links
from .methods.get_chat_event_log import get_chat_event_log
from .methods.get_chat_gifts import get_chat_gifts
from .methods.get_chat_history import get_chat_history
from .methods.get_chat_history_count import get_chat_history_count
from .methods.get_chat_invite_link import get_chat_invite_link
from .methods.get_chat_invite_link_joiners import get_chat_invite_link_joiners
from .methods.get_chat_invite_link_joiners_count import get_chat_invite_link_joiners_count
from .methods.get_chat_join_requests import get_chat_join_requests
from .methods.get_chat_member import get_chat_member
from .methods.get_chat_members import get_chat_members
from .methods.get_chat_members_count import get_chat_members_count
from .methods.get_chat_menu_button import get_chat_menu_button
from .methods.get_chat_online_count import get_chat_online_count
from .methods.get_chat_photos import get_chat_photos
from .methods.get_chat_photos_count import get_chat_photos_count
from .methods.get_chat_share_theme_backdrops import get_chat_share_theme_backdrops
from .methods.get_chat_stories import get_chat_stories
from .methods.get_chats_to_send_stories import get_chats_to_send_stories
from .methods.get_common_chats import get_common_chats
from .methods.get_connected_bots import get_connected_bots
from .methods.get_contacts import get_contacts
from .methods.get_contacts_count import get_contacts_count
from .methods.get_custom_emoji_stickers import get_custom_emoji_stickers
from .methods.get_default_emoji_statuses import get_default_emoji_statuses
from .methods.get_dialogs import get_dialogs
from .methods.get_dialogs_count import get_dialogs_count
from .methods.get_discussion_message import get_discussion_message
from .methods.get_discussion_replies import get_discussion_replies
from .methods.get_discussion_replies_count import get_discussion_replies_count
from .methods.get_fact_checks import get_fact_checks
from .methods.get_file import get_file
from .methods.get_folder_invite_links import get_folder_invite_links
from .methods.get_folders import get_folders
from .methods.get_forum_topic_icon_stickers import get_forum_topic_icon_stickers
from .methods.get_forum_topics import get_forum_topics
from .methods.get_forum_topics_by_id import get_forum_topics_by_id
from .methods.get_game_high_scores import get_game_high_scores
from .methods.get_giveaway_info import get_giveaway_info
from .methods.get_global_privacy_settings import get_global_privacy_settings
from .methods.get_inline_bot_results import get_inline_bot_results
from .methods.get_managed_bot_access_settings import get_managed_bot_access_settings
from .methods.get_managed_bot_token import get_managed_bot_token
from .methods.get_me import get_me
from .methods.get_media_group import get_media_group
from .methods.get_message_reactors import get_message_reactors
from .methods.get_message_read_date import get_message_read_date
from .methods.get_messages import get_messages
from .methods.get_my_boosts import get_my_boosts
from .methods.get_my_description import get_my_description
from .methods.get_my_name import get_my_name
from .methods.get_my_short_description import get_my_short_description
from .methods.get_my_star_balance import get_my_star_balance
from .methods.get_nearby_chats import get_nearby_chats
from .methods.get_password_hint import get_password_hint
from .methods.get_pinned_stories import get_pinned_stories
from .methods.get_privacy import get_privacy
from .methods.get_quick_replies import get_quick_replies
from .methods.get_quick_reply_messages import get_quick_reply_messages
from .methods.get_saved_dialogs import get_saved_dialogs
from .methods.get_saved_history import get_saved_history
from .methods.get_saved_reaction_tags import get_saved_reaction_tags
from .methods.get_send_as_chats import get_send_as_chats
from .methods.get_similar_channels import get_similar_channels
from .methods.get_star_subscriptions import get_star_subscriptions
from .methods.get_star_transactions import get_star_transactions
from .methods.get_sticker_set import get_sticker_set
from .methods.get_stories import get_stories
from .methods.get_stories_archive import get_stories_archive
from .methods.get_stories_max_ids import get_stories_max_ids
from .methods.get_stories_views import get_stories_views
from .methods.get_story_albums import get_story_albums
from .methods.get_story_reactions import get_story_reactions
from .methods.get_story_viewers import get_story_viewers
from .methods.get_unique_gift import get_unique_gift
from .methods.get_user_chat_boosts import get_user_chat_boosts
from .methods.get_user_gifts import get_user_gifts
from .methods.get_user_personal_chat_messages import get_user_personal_chat_messages
from .methods.get_user_profile_audios import get_user_profile_audios
from .methods.get_users import get_users
from .methods.gift_premium_subscription import gift_premium_subscription
from .methods.guess_extension import guess_extension
from .methods.guess_mime_type import guess_mime_type
from .methods.hide_all_stories import hide_all_stories
from .methods.hide_chat_stories import hide_chat_stories
from .methods.hide_general_forum_topic import hide_general_forum_topic
from .methods.hide_gift import hide_gift
from .methods.import_contacts import import_contacts
from .methods.increment_story_views import increment_story_views
from .methods.initialize import initialize
from .methods.invite_users_to_bot import invite_users_to_bot
from .methods.invoke import invoke
from .methods.join_chat import join_chat
from .methods.join_folder import join_folder
from .methods.leave_chat import leave_chat
from .methods.leave_folder import leave_folder
from .methods.load_plugins import load_plugins
from .methods.log_out import log_out
from .methods.mark_chat_unread import mark_chat_unread
from .methods.mark_checklist_tasks_as_done import mark_checklist_tasks_as_done
from .methods.pin_chat_message import pin_chat_message
from .methods.pin_stories import pin_stories
from .methods.pin_stories_to_top import pin_stories_to_top
from .methods.post_story import post_story
from .methods.promote_chat_member import promote_chat_member
from .methods.read_business_message import read_business_message
from .methods.read_chat_history import read_chat_history
from .methods.read_stories import read_stories
from .methods.recover_password import recover_password
from .methods.refund_star_payment import refund_star_payment
from .methods.remove_business_account_profile_photo import remove_business_account_profile_photo
from .methods.remove_chat_verification import remove_chat_verification
from .methods.remove_cloud_password import remove_cloud_password
from .methods.remove_my_profile_photo import remove_my_profile_photo
from .methods.remove_user_verification import remove_user_verification
from .methods.rename_quick_reply import rename_quick_reply
from .methods.reopen_forum_topic import reopen_forum_topic
from .methods.reorder_folders import reorder_folders
from .methods.reorder_story_albums import reorder_story_albums
from .methods.reorder_usernames import reorder_usernames
from .methods.replace_managed_bot_token import replace_managed_bot_token
from .methods.replace_sticker_in_set import replace_sticker_in_set
from .methods.report_stories import report_stories
from .methods.repost_story import repost_story
from .methods.request_callback_answer import request_callback_answer
from .methods.resend_code import resend_code
from .methods.resolve_peer import resolve_peer
from .methods.restart import restart
from .methods.restrict_chat_member import restrict_chat_member
from .methods.retract_vote import retract_vote
from .methods.revoke_chat_invite_link import revoke_chat_invite_link
from .methods.run import _run_idle, run
from .methods.save_file import save_file
from .methods.save_prepared_inline_message import save_prepared_inline_message
from .methods.save_prepared_keyboard_button import save_prepared_keyboard_button
from .methods.search_gifts_for_resale import search_gifts_for_resale
from .methods.search_global import search_global
from .methods.search_global_count import search_global_count
from .methods.search_messages import search_messages
from .methods.search_messages_count import search_messages_count
from .methods.search_posts import search_posts
from .methods.search_stories import search_stories
from .methods.send_animation import send_animation
from .methods.send_audio import send_audio
from .methods.send_cached_media import send_cached_media
from .methods.send_chat_action import send_chat_action
from .methods.send_chat_join_request_web_app import send_chat_join_request_web_app
from .methods.send_checklist import send_checklist
from .methods.send_code import send_code
from .methods.send_contact import send_contact
from .methods.send_dice import send_dice
from .methods.send_document import send_document
from .methods.send_game import send_game
from .methods.send_gift import send_gift
from .methods.send_inline_bot_result import send_inline_bot_result
from .methods.send_invoice import send_invoice
from .methods.send_live_photo import send_live_photo
from .methods.send_location import send_location
from .methods.send_media_group import send_media_group
from .methods.send_message import send_message
from .methods.send_message_draft import send_message_draft
from .methods.send_paid_media import send_paid_media
from .methods.send_paid_reaction import send_paid_reaction
from .methods.send_photo import send_photo
from .methods.send_poll import send_poll
from .methods.send_reaction import send_reaction
from .methods.send_recovery_code import send_recovery_code
from .methods.send_resold_gift import send_resold_gift
from .methods.send_rich_message import send_rich_message
from .methods.send_rich_message_draft import send_rich_message_draft
from .methods.send_shared_widget import send_shared_widget
from .methods.send_sticker import send_sticker
from .methods.send_story import send_story
from .methods.send_story_reaction import send_story_reaction
from .methods.send_venue import send_venue
from .methods.send_video import send_video
from .methods.send_video_note import send_video_note
from .methods.send_voice import send_voice
from .methods.send_widget import send_widget
from .methods.set_administrator_title import set_administrator_title
from .methods.set_birthdate import set_birthdate
from .methods.set_bot_commands import set_bot_commands
from .methods.set_bot_default_privileges import set_bot_default_privileges
from .methods.set_business_account_bio import set_business_account_bio
from .methods.set_business_account_gift_settings import set_business_account_gift_settings
from .methods.set_business_account_name import set_business_account_name
from .methods.set_business_account_profile_photo import set_business_account_profile_photo
from .methods.set_business_account_username import set_business_account_username
from .methods.set_business_away_message import set_business_away_message
from .methods.set_business_greeting_message import set_business_greeting_message
from .methods.set_business_intro import set_business_intro
from .methods.set_business_location import set_business_location
from .methods.set_business_opening_hours import set_business_opening_hours
from .methods.set_chat_description import set_chat_description
from .methods.set_chat_emoji_status import set_chat_emoji_status
from .methods.set_chat_member_tag import set_chat_member_tag
from .methods.set_chat_menu_button import set_chat_menu_button
from .methods.set_chat_permissions import set_chat_permissions
from .methods.set_chat_photo import set_chat_photo
from .methods.set_chat_protected_content import set_chat_protected_content
from .methods.set_chat_sticker_set import set_chat_sticker_set
from .methods.set_chat_title import set_chat_title
from .methods.set_chat_username import set_chat_username
from .methods.set_custom_emoji_sticker_set_thumbnail import set_custom_emoji_sticker_set_thumbnail
from .methods.set_emoji_status import set_emoji_status
from .methods.set_game_score import set_game_score
from .methods.set_gift_resale_price import set_gift_resale_price
from .methods.set_global_privacy_settings import set_global_privacy_settings
from .methods.set_managed_bot_access_settings import set_managed_bot_access_settings
from .methods.set_my_description import set_my_description
from .methods.set_my_name import set_my_name
from .methods.set_my_profile_photo import set_my_profile_photo
from .methods.set_my_settings import set_my_settings
from .methods.set_my_short_description import set_my_short_description
from .methods.set_passport_data_errors import set_passport_data_errors
from .methods.set_personal_chat import set_personal_chat
from .methods.set_privacy import set_privacy
from .methods.set_profile_photo import set_profile_photo
from .methods.set_profile_widget_chat_data import set_profile_widget_chat_data
from .methods.set_profile_widget_data import set_profile_widget_data
from .methods.set_saved_reaction_tag_title import set_saved_reaction_tag_title
from .methods.set_send_as_chat import set_send_as_chat
from .methods.set_slow_mode import set_slow_mode
from .methods.set_sticker_emoji_list import set_sticker_emoji_list
from .methods.set_sticker_keywords import set_sticker_keywords
from .methods.set_sticker_mask_position import set_sticker_mask_position
from .methods.set_sticker_position_in_set import set_sticker_position_in_set
from .methods.set_sticker_set_thumbnail import set_sticker_set_thumbnail
from .methods.set_sticker_set_title import set_sticker_set_title
from .methods.set_user_emoji_status import set_user_emoji_status
from .methods.set_username import set_username
from .methods.show_all_stories import show_all_stories
from .methods.show_chat_stories import show_chat_stories
from .methods.show_gift import show_gift
from .methods.sign_in import sign_in
from .methods.sign_in_bot import sign_in_bot
from .methods.sign_up import sign_up
from .methods.start import start
from .methods.stop import _do_stop, _hard_stop, stop
from .methods.stop_message_live_location import stop_message_live_location
from .methods.stop_poll import stop_poll
from .methods.stop_transmission import stop_transmission
from .methods.stream_media import stream_media
from .methods.terminate import terminate
from .methods.toggle_username import toggle_username
from .methods.transcribe_audio import transcribe_audio
from .methods.transfer_business_account_stars import transfer_business_account_stars
from .methods.transfer_gift import transfer_gift
from .methods.translate_message_text import translate_message_text
from .methods.translate_text import translate_text
from .methods.unarchive_chats import unarchive_chats
from .methods.unban_chat_member import unban_chat_member
from .methods.unblock_user import unblock_user
from .methods.unhide_general_forum_topic import unhide_general_forum_topic
from .methods.unpin_all_chat_messages import unpin_all_chat_messages
from .methods.unpin_chat_message import unpin_chat_message
from .methods.unpin_stories import unpin_stories
from .methods.update_chat_color import update_chat_color
from .methods.update_color import update_color
from .methods.update_profile import update_profile
from .methods.upgrade_gift import upgrade_gift
from .methods.upload_sticker_file import upload_sticker_file
from .methods.verify_chat import verify_chat
from .methods.verify_user import verify_user
from .methods.vote_poll import vote_poll

__all__ = ["WORKERS", "Client", "ainput", "compose", "idle", "random_id"]


class Client(ClientBase):
    """A Telegram MTProto client, drop-in compatible with a Pyrogram bot.

    A client signs in as a bot (with a ``bot_token``) or as a user account (a
    phone number, asked for on the console the first time), and keeps the
    session in Pyrogram's ``{name}.session`` file, so later runs skip the
    login. Register handlers with the ``on_*`` decorators or
    :meth:`add_handler`, then either call :meth:`run` to start the client and
    handle updates until the process gets a stop signal, or use
    ``async with app:`` (or :meth:`start` and :meth:`stop`) to make API calls
    from your own code.

    Constructing a client doesn't connect to Telegram: :meth:`start` does.

    Args:
        name: The session's name: the session file is ``{name}.session`` in
            ``workdir``. ``"oxigram"`` when left out.
        api_id: Your application's API id, from https://my.telegram.org.
            Required to connect.
        api_hash: Your application's API hash, from https://my.telegram.org.
            Required to connect.

    Keyword Args:
        app_version (str): The application version reported to Telegram, which
            lists it among the account's active sessions. ``"oxigram"`` and
            the library version by default.
        device_model (str): The device model reported to Telegram. The Python
            implementation and version by default.
        system_version (str): The operating system reported to Telegram. The OS
            name and release by default.
        lang_code (str): The language code reported to Telegram (lowercased),
            ``"en"`` by default.
        ipv6 (bool): Connect to Telegram over IPv6.
        proxy (dict): A proxy to connect through, as a dict with ``scheme``,
            ``hostname``, ``port`` and optionally ``username`` and
            ``password``. Only the ``"socks5"`` scheme is supported: another
            one logs a warning and the client connects directly.
        test_mode (bool): Connect to Telegram's test servers instead of the
            production ones.
        bot_token (str): The token of a bot, from @BotFather. When the session is
            not signed in yet, :meth:`start` signs in as this bot instead of
            asking for a phone number.
        session_string (str): A session exported with
            :meth:`export_session_string` (or by Pyrogram) to sign in with.
            The session is then kept in memory, and no session file is
            written.
        in_memory (bool): Keep the session in memory instead of writing a session
            file; it is lost when the process exits unless you export it
            with :meth:`export_session_string`.
        phone_number (str): Accepted for Pyrogram compatibility and stored on the
            client, but sign-in doesn't use it: without a ``bot_token``,
            :meth:`start` asks for the phone number on the console.
        phone_code (str): Accepted for Pyrogram compatibility and stored on the
            client, but sign-in doesn't use it: the console login asks for
            the code.
        password (str): Accepted for Pyrogram compatibility and stored on the
            client, but sign-in doesn't use it: the console login asks for
            the two-step verification password.
        workers (int): How many updates are handled at once, and the size of the
            thread pool that runs plain (non-``async``) handlers and filters.
            The number of CPUs plus 4, at most 32, by default.
        workdir (str | Path): The directory the session file goes in, created if missing.
            The current directory by default (the ``pyrogram``/``hydrogram``
            shims default to the running script's directory, as Pyrogram).
        plugins (dict): Load handlers from a package on start, as a dict:
            ``{"root": "plugins"}`` imports every module of the ``plugins``
            package and registers the functions decorated with
            ``@Client.on_*`` in them. An optional ``"exclude"`` list names
            modules to skip. See :meth:`load_plugins`.
        parse_mode (ParseMode): How text and captions are parsed when a method isn't
            given a ``parse_mode``: :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless set. :meth:`set_parse_mode` changes
            it later.
        no_updates (bool): Receive no updates: the client only makes API calls, and
            handlers never run.
        catch_up (bool): On start, also receive the updates that arrived while
            the client was offline (since the session last stopped), before
            the new ones. Off by default: like Pyrogram, a started client
            only sees updates from then on.
        takeout (bool): Accepted for Pyrogram compatibility but has no effect in
            oxigram; passing it logs a warning.
        sleep_threshold (int): Flood waits up to this many seconds are slept
            through and the request sent again; longer ones raise
            :class:`~oxigram.errors.FloodWait`. ``10`` by default.
        hide_password (bool): Accepted for Pyrogram compatibility; the console
            login always hides the password as you type it, whatever this
            is set to.
        max_concurrent_transmissions (int): Accepted for Pyrogram compatibility
            but has no effect: the native core paces uploads and downloads
            itself.

    Raises:
        TypeError: When given a keyword argument not listed here.

    Example:
        ```python
        from oxigram import Client, filters

        # A bot: signs in with its token on the first run
        app = Client("my_bot", api_id=12345, api_hash="0123456789abcdef", bot_token="123:ABC")


        @app.on_message(filters.command("start"))
        async def start(client, message):
            await message.reply_text("Hi!")


        app.run()  # handle updates until Ctrl+C
        ```

        ```python
        import asyncio

        from oxigram import Client


        async def main():
            # A user account: asks for the phone number and code on the first run
            async with Client("my_account", api_id=12345, api_hash="0123456789abcdef") as app:
                await app.send_message("me", "Hello from oxigram!")


        asyncio.run(main())
        ```
    """

    # -- lifecycle --------------------------------------------------------

    start = start
    stop = stop
    _do_stop = _do_stop
    _hard_stop = _hard_stop
    run = run
    _run_idle = _run_idle
    connect = connect
    initialize = initialize
    terminate = terminate
    disconnect = disconnect
    restart = restart
    stop_transmission = stop_transmission
    export_session_string = export_session_string

    def __enter__(self) -> Client:
        return resolve(self.start(), (self,))

    def __exit__(self, *args: Any) -> None:
        with contextlib.suppress(ConnectionError):
            resolve(self.stop(), (self,))

    async def __aenter__(self) -> Client:
        return await self.start()

    async def __aexit__(self, *args: Any) -> None:
        with contextlib.suppress(ConnectionError):
            await self.stop()

    # -- plugins ------------------------------------------------------------

    load_plugins = load_plugins

    # -- users & messaging ------------------------------------------------------

    get_me = get_me
    get_users = get_users
    get_messages = get_messages
    get_chat_history = get_chat_history
    get_chat_history_count = get_chat_history_count
    send_message = send_message
    send_message_draft = send_message_draft
    send_rich_message = send_rich_message
    send_rich_message_draft = send_rich_message_draft
    send_photo = send_photo
    send_live_photo = send_live_photo
    send_document = send_document
    send_video = send_video
    send_audio = send_audio
    send_voice = send_voice
    send_animation = send_animation
    send_sticker = send_sticker
    send_video_note = send_video_note
    send_location = send_location
    send_venue = send_venue
    send_contact = send_contact
    send_dice = send_dice
    send_media_group = send_media_group
    send_cached_media = send_cached_media
    send_chat_action = send_chat_action
    send_game = send_game
    send_invoice = send_invoice
    send_checklist = send_checklist
    send_widget = send_widget
    send_shared_widget = send_shared_widget
    edit_message_widget_data = edit_message_widget_data
    edit_shared_widget_data = edit_shared_widget_data
    send_paid_media = send_paid_media
    send_reaction = send_reaction
    delete_message_reaction = delete_message_reaction
    delete_all_message_reactions = delete_all_message_reactions
    get_available_reactions = get_available_reactions
    send_poll = send_poll
    edit_message_text = edit_message_text
    edit_message_caption = edit_message_caption
    edit_message_media = edit_message_media
    edit_ephemeral_message_text = edit_ephemeral_message_text
    edit_ephemeral_message_caption = edit_ephemeral_message_caption
    edit_ephemeral_message_media = edit_ephemeral_message_media
    edit_ephemeral_message_reply_markup = edit_ephemeral_message_reply_markup
    delete_ephemeral_message = delete_ephemeral_message
    edit_message_checklist = edit_message_checklist
    mark_checklist_tasks_as_done = mark_checklist_tasks_as_done
    add_checklist_tasks = add_checklist_tasks
    edit_message_live_location = edit_message_live_location
    stop_message_live_location = stop_message_live_location
    edit_message_reply_markup = edit_message_reply_markup
    delete_messages = delete_messages
    forward_messages = forward_messages
    copy_message = copy_message
    copy_messages = copy_messages
    approve_suggested_post = approve_suggested_post
    decline_suggested_post = decline_suggested_post
    copy_media_group = copy_media_group
    get_media_group = get_media_group
    read_chat_history = read_chat_history
    search_messages = search_messages
    search_messages_count = search_messages_count
    search_global = search_global
    search_global_count = search_global_count
    vote_poll = vote_poll
    retract_vote = retract_vote
    stop_poll = stop_poll
    get_discussion_message = get_discussion_message
    get_discussion_replies = get_discussion_replies
    get_discussion_replies_count = get_discussion_replies_count
    get_custom_emoji_stickers = get_custom_emoji_stickers
    edit_inline_text = edit_inline_text
    edit_inline_caption = edit_inline_caption
    edit_inline_media = edit_inline_media
    edit_inline_reply_markup = edit_inline_reply_markup
    block_user = block_user
    unblock_user = unblock_user
    delete_profile_photos = delete_profile_photos
    get_chat_photos = get_chat_photos
    get_user_profile_audios = get_user_profile_audios
    get_user_personal_chat_messages = get_user_personal_chat_messages
    get_chat_photos_count = get_chat_photos_count
    get_common_chats = get_common_chats
    get_default_emoji_statuses = get_default_emoji_statuses
    set_emoji_status = set_emoji_status
    set_profile_photo = set_profile_photo
    set_username = set_username
    update_profile = update_profile

    # -- callbacks and inline queries -------------------------------------------

    answer_callback_query = answer_callback_query
    answer_inline_query = answer_inline_query

    # -- media download --------------------------------------------------------

    download_media = download_media
    get_file = get_file
    stream_media = stream_media
    guess_mime_type = guess_mime_type
    guess_extension = guess_extension

    # -- user accounts --------------------------------------------------------

    send_code = send_code
    sign_in = sign_in
    check_password = check_password
    get_password_hint = get_password_hint
    log_out = log_out
    _authorize = _authorize
    sign_in_bot = sign_in_bot
    sign_up = sign_up
    resend_code = resend_code
    recover_password = recover_password
    send_recovery_code = send_recovery_code
    accept_terms_of_service = accept_terms_of_service
    enable_cloud_password = enable_cloud_password
    change_cloud_password = change_cloud_password
    remove_cloud_password = remove_cloud_password

    # -- raw TL escape hatch ---------------------------------------------------

    resolve_peer = resolve_peer
    invoke = invoke
    save_file = save_file

    # -- chat administration ------------------------------------------------------

    get_chat = get_chat
    get_dialogs = get_dialogs
    get_dialogs_count = get_dialogs_count
    get_chat_member = get_chat_member
    get_chat_members_count = get_chat_members_count
    get_chat_members = get_chat_members
    ban_chat_member = ban_chat_member
    unban_chat_member = unban_chat_member
    restrict_chat_member = restrict_chat_member
    promote_chat_member = promote_chat_member
    pin_chat_message = pin_chat_message
    unpin_chat_message = unpin_chat_message
    unpin_all_chat_messages = unpin_all_chat_messages
    set_chat_title = set_chat_title
    set_chat_sticker_set = set_chat_sticker_set
    delete_chat_sticker_set = delete_chat_sticker_set
    set_chat_description = set_chat_description
    set_chat_protected_content = set_chat_protected_content
    set_slow_mode = set_slow_mode
    set_chat_username = set_chat_username
    mark_chat_unread = mark_chat_unread
    delete_chat_photo = delete_chat_photo
    set_send_as_chat = set_send_as_chat
    delete_user_history = delete_user_history
    set_administrator_title = set_administrator_title
    set_chat_member_tag = set_chat_member_tag
    archive_chats = archive_chats
    unarchive_chats = unarchive_chats
    set_chat_permissions = set_chat_permissions
    join_chat = join_chat
    leave_chat = leave_chat
    add_chat_members = add_chat_members
    create_group = create_group
    create_supergroup = create_supergroup
    create_channel = create_channel
    delete_channel = delete_channel
    delete_supergroup = delete_supergroup
    get_chat_online_count = get_chat_online_count
    get_send_as_chats = get_send_as_chats
    get_nearby_chats = get_nearby_chats
    set_chat_photo = set_chat_photo
    get_chat_event_log = get_chat_event_log

    # -- invite links ------------------------------------------------------------

    create_chat_invite_link = create_chat_invite_link
    edit_chat_invite_link = edit_chat_invite_link
    create_chat_subscription_invite_link = create_chat_subscription_invite_link
    edit_chat_subscription_invite_link = edit_chat_subscription_invite_link
    revoke_chat_invite_link = revoke_chat_invite_link
    export_chat_invite_link = export_chat_invite_link
    get_chat_invite_link = get_chat_invite_link
    delete_chat_invite_link = delete_chat_invite_link
    delete_chat_admin_invite_links = delete_chat_admin_invite_links
    get_chat_admin_invite_links = get_chat_admin_invite_links
    get_chat_admin_invite_links_count = get_chat_admin_invite_links_count
    get_chat_admins_with_invite_links = get_chat_admins_with_invite_links
    get_chat_invite_link_joiners = get_chat_invite_link_joiners
    get_chat_invite_link_joiners_count = get_chat_invite_link_joiners_count
    get_chat_join_requests = get_chat_join_requests
    approve_chat_join_request = approve_chat_join_request
    decline_chat_join_request = decline_chat_join_request
    answer_chat_join_request_query = answer_chat_join_request_query
    send_chat_join_request_web_app = send_chat_join_request_web_app
    approve_all_chat_join_requests = approve_all_chat_join_requests
    decline_all_chat_join_requests = decline_all_chat_join_requests

    # -- bots --------------------------------------------------------------------

    set_bot_commands = set_bot_commands
    get_bot_commands = get_bot_commands
    delete_bot_commands = delete_bot_commands
    set_chat_menu_button = set_chat_menu_button
    get_chat_menu_button = get_chat_menu_button
    set_bot_default_privileges = set_bot_default_privileges
    get_bot_default_privileges = get_bot_default_privileges
    get_business_connection = get_business_connection
    read_business_message = read_business_message
    delete_business_messages = delete_business_messages
    set_business_account_name = set_business_account_name
    set_business_account_username = set_business_account_username
    set_business_account_bio = set_business_account_bio
    set_business_account_profile_photo = set_business_account_profile_photo
    remove_business_account_profile_photo = remove_business_account_profile_photo
    set_business_account_gift_settings = set_business_account_gift_settings
    get_business_account_star_balance = get_business_account_star_balance
    transfer_business_account_stars = transfer_business_account_stars
    get_business_account_gifts = get_business_account_gifts
    convert_gift_to_stars = convert_gift_to_stars
    upgrade_gift = upgrade_gift
    transfer_gift = transfer_gift
    delete_business_account_gift = delete_business_account_gift
    post_story = post_story
    delete_story = delete_story
    get_user_chat_boosts = get_user_chat_boosts
    get_boosts_status = get_boosts_status
    get_boosts = get_boosts
    get_my_boosts = get_my_boosts
    apply_boost = apply_boost
    get_similar_channels = get_similar_channels
    get_folders = get_folders
    create_folder = create_folder
    edit_folder = edit_folder
    delete_folder = delete_folder
    reorder_folders = reorder_folders
    create_folder_invite_link = create_folder_invite_link
    get_folder_invite_links = get_folder_invite_links
    edit_folder_invite_link = edit_folder_invite_link
    delete_folder_invite_link = delete_folder_invite_link
    check_folder_invite_link = check_folder_invite_link
    join_folder = join_folder
    leave_folder = leave_folder
    get_saved_dialogs = get_saved_dialogs
    get_saved_history = get_saved_history
    delete_saved_history = delete_saved_history
    get_saved_reaction_tags = get_saved_reaction_tags
    set_saved_reaction_tag_title = set_saved_reaction_tag_title
    get_message_read_date = get_message_read_date
    get_message_reactors = get_message_reactors
    translate_text = translate_text
    translate_message_text = translate_message_text
    transcribe_audio = transcribe_audio
    get_fact_checks = get_fact_checks
    search_posts = search_posts
    update_color = update_color
    update_chat_color = update_chat_color
    set_chat_emoji_status = set_chat_emoji_status
    toggle_username = toggle_username
    reorder_usernames = reorder_usernames
    set_birthdate = set_birthdate
    get_birthdays = get_birthdays
    set_personal_chat = set_personal_chat
    set_passport_data_errors = set_passport_data_errors
    set_business_opening_hours = set_business_opening_hours
    set_business_location = set_business_location
    set_business_intro = set_business_intro
    set_business_greeting_message = set_business_greeting_message
    set_business_away_message = set_business_away_message
    get_quick_replies = get_quick_replies
    get_quick_reply_messages = get_quick_reply_messages
    delete_quick_reply = delete_quick_reply
    rename_quick_reply = rename_quick_reply
    get_connected_bots = get_connected_bots
    connect_bot = connect_bot
    disconnect_bot = disconnect_bot
    get_privacy = get_privacy
    set_privacy = set_privacy
    get_global_privacy_settings = get_global_privacy_settings
    set_global_privacy_settings = set_global_privacy_settings
    send_paid_reaction = send_paid_reaction
    get_star_subscriptions = get_star_subscriptions
    edit_star_subscription = edit_star_subscription
    show_gift = show_gift
    hide_gift = hide_gift
    set_gift_resale_price = set_gift_resale_price
    search_gifts_for_resale = search_gifts_for_resale
    send_resold_gift = send_resold_gift
    get_giveaway_info = get_giveaway_info
    answer_web_app_query = answer_web_app_query
    answer_guest_query = answer_guest_query
    get_managed_bot_token = get_managed_bot_token
    replace_managed_bot_token = replace_managed_bot_token
    get_managed_bot_access_settings = get_managed_bot_access_settings
    set_managed_bot_access_settings = set_managed_bot_access_settings
    save_prepared_inline_message = save_prepared_inline_message
    save_prepared_keyboard_button = save_prepared_keyboard_button
    answer_pre_checkout_query = answer_pre_checkout_query
    answer_widget_query = answer_widget_query
    answer_shipping_query = answer_shipping_query
    create_invoice_link = create_invoice_link
    refund_star_payment = refund_star_payment
    get_my_star_balance = get_my_star_balance
    get_star_transactions = get_star_transactions
    edit_user_star_subscription = edit_user_star_subscription
    get_available_gifts = get_available_gifts
    send_gift = send_gift
    gift_premium_subscription = gift_premium_subscription
    get_user_gifts = get_user_gifts
    get_chat_gifts = get_chat_gifts
    get_unique_gift = get_unique_gift
    verify_user = verify_user
    verify_chat = verify_chat
    set_my_name = set_my_name
    get_my_name = get_my_name
    set_my_description = set_my_description
    get_my_description = get_my_description
    set_my_short_description = set_my_short_description
    get_my_short_description = get_my_short_description
    set_my_profile_photo = set_my_profile_photo
    remove_my_profile_photo = remove_my_profile_photo
    set_my_settings = set_my_settings
    invite_users_to_bot = invite_users_to_bot
    set_profile_widget_data = set_profile_widget_data
    set_profile_widget_chat_data = set_profile_widget_chat_data
    get_chat_share_theme_backdrops = get_chat_share_theme_backdrops
    remove_user_verification = remove_user_verification
    remove_chat_verification = remove_chat_verification
    set_user_emoji_status = set_user_emoji_status
    get_sticker_set = get_sticker_set
    upload_sticker_file = upload_sticker_file
    create_new_sticker_set = create_new_sticker_set
    add_sticker_to_set = add_sticker_to_set
    set_sticker_position_in_set = set_sticker_position_in_set
    delete_sticker_from_set = delete_sticker_from_set
    replace_sticker_in_set = replace_sticker_in_set
    set_sticker_emoji_list = set_sticker_emoji_list
    set_sticker_keywords = set_sticker_keywords
    set_sticker_mask_position = set_sticker_mask_position
    set_sticker_set_title = set_sticker_set_title
    set_sticker_set_thumbnail = set_sticker_set_thumbnail
    set_custom_emoji_sticker_set_thumbnail = set_custom_emoji_sticker_set_thumbnail
    delete_sticker_set = delete_sticker_set
    set_game_score = set_game_score
    get_game_high_scores = get_game_high_scores
    get_inline_bot_results = get_inline_bot_results
    send_inline_bot_result = send_inline_bot_result
    request_callback_answer = request_callback_answer

    # -- forum topics --------------------------------------------------------------

    create_forum_topic = create_forum_topic
    edit_forum_topic = edit_forum_topic
    close_forum_topic = close_forum_topic
    reopen_forum_topic = reopen_forum_topic
    delete_forum_topic = delete_forum_topic
    hide_general_forum_topic = hide_general_forum_topic
    unhide_general_forum_topic = unhide_general_forum_topic
    get_forum_topic_icon_stickers = get_forum_topic_icon_stickers
    get_forum_topics = get_forum_topics
    get_forum_topics_by_id = get_forum_topics_by_id

    # -- stories --------------------------------------------------------------------

    send_story = send_story
    repost_story = repost_story
    forward_story = forward_story
    create_story_album = create_story_album
    edit_story_album = edit_story_album
    delete_story_album = delete_story_album
    reorder_story_albums = reorder_story_albums
    get_story_albums = get_story_albums
    get_album_stories = get_album_stories
    edit_story = edit_story
    delete_stories = delete_stories
    pin_stories = pin_stories
    unpin_stories = unpin_stories
    get_stories = get_stories
    get_chat_stories = get_chat_stories
    get_pinned_stories = get_pinned_stories
    get_stories_archive = get_stories_archive
    read_stories = read_stories
    export_story_link = export_story_link
    send_story_reaction = send_story_reaction
    get_story_viewers = get_story_viewers
    get_story_reactions = get_story_reactions
    get_stories_views = get_stories_views
    increment_story_views = increment_story_views
    report_stories = report_stories
    get_all_stories = get_all_stories
    hide_chat_stories = hide_chat_stories
    show_chat_stories = show_chat_stories
    hide_all_stories = hide_all_stories
    show_all_stories = show_all_stories
    activate_stealth_mode = activate_stealth_mode
    can_send_story = can_send_story
    get_chats_to_send_stories = get_chats_to_send_stories
    get_stories_max_ids = get_stories_max_ids
    pin_stories_to_top = pin_stories_to_top
    search_stories = search_stories

    # -- contacts ----------------------------------------------------------------

    add_contact = add_contact
    delete_contacts = delete_contacts
    get_contacts = get_contacts
    get_contacts_count = get_contacts_count
    import_contacts = import_contacts

    # Usable on an instance and on the class (plugins); see `decorators`.

    on_message = _HybridDecorator(MessageHandler)
    """Register a handler for new messages.

    The handler is called as ``async def handler(client, message)`` with
    each new :class:`~oxigram.types.Message`. A message just scheduled for
    later arrives here too, with ``scheduled`` set (``filters.scheduled``
    matches it).

    Use it on a client (``@app.on_message(...)``) to register the handler at
    once, or on the class (``@Client.on_message(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_message(filters.private & filters.text)
        async def echo(client, message):
            await message.reply_text(message.text)
        ```
    """

    on_edited_message = _HybridDecorator(EditedMessageHandler)
    """Register a handler for edited messages.

    The handler is called as ``async def handler(client, message)`` with the
    :class:`~oxigram.types.Message` as it is after the edit.

    Use it on a client (``@app.on_edited_message(...)``) to register the handler
    at once, or on the class (``@Client.on_edited_message(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_edited_message(filters.group)
        async def edited(client, message):
            print(f"{message.id} now reads: {message.text}")
        ```
    """

    on_callback_query = _HybridDecorator(CallbackQueryHandler)
    """Register a handler for presses of inline keyboard buttons.

    The handler is called as ``async def handler(client, callback_query)``
    with a :class:`~oxigram.types.CallbackQuery` each time a user presses a
    callback button of one of the bot's inline keyboards. Answer it with
    :meth:`~oxigram.types.CallbackQuery.answer`, or the user's client keeps
    showing a loading indicator for a while.

    Use it on a client (``@app.on_callback_query(...)``) to register the handler
    at once, or on the class (``@Client.on_callback_query(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_callback_query(filters.regex("^like$"))
        async def like(client, callback_query):
            await callback_query.answer("Thanks!")
        ```
    """

    on_inline_query = _HybridDecorator(InlineQueryHandler)
    """Register a handler for inline queries.

    The handler is called as ``async def handler(client, inline_query)`` with
    an :class:`~oxigram.types.InlineQuery` each time a user types
    ``@your_bot query`` in a chat. Bots only, with inline mode turned on in
    @BotFather.

    Use it on a client (``@app.on_inline_query(...)``) to register the handler
    at once, or on the class (``@Client.on_inline_query(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_inline_query()
        async def search(client, inline_query):
            await inline_query.answer([...])
        ```
    """

    on_raw_update = _RawHybridDecorator()
    """Register a handler for every update, as raw Telegram objects.

    The handler is called as ``async def handler(client, update, users,
    chats)`` with each update the client receives: ``update`` is the raw
    ``Update*`` object from :mod:`oxigram.raw`, and ``users`` and ``chats``
    are dicts of the raw users and chats that came with it, keyed by their
    bare ids. Raw handlers take no filters.

    Use it on a client (``@app.on_raw_update(...)``) to register the handler at
    once, or on the class (``@Client.on_raw_update(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler that takes the
            update gets it; ``0`` by default.

    Example:
        ```python
        @app.on_raw_update()
        async def raw(client, update, users, chats):
            print(type(update).__name__)
        ```
    """

    on_deleted_messages = _HybridDecorator(DeletedMessagesHandler)
    """Register a handler for deleted messages.

    The handler is called as ``async def handler(client, messages)`` with a
    list of :class:`~oxigram.types.Message` objects that carry only their
    ``id``. In channels and supergroups their ``chat`` is set; elsewhere
    Telegram doesn't say which chat the messages were in, and ``chat`` is
    ``None``. The filters pass when any one of the messages passes them.

    Use it on a client (``@app.on_deleted_messages(...)``) to register the
    handler at once, or on the class (``@Client.on_deleted_messages(...)``) in a
    plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_deleted_messages()
        async def deleted(client, messages):
            print("Deleted:", [m.id for m in messages])
        ```
    """

    on_user_status = _HybridDecorator(UserStatusHandler)
    """Register a handler for users going online or offline.

    The handler is called as ``async def handler(client, user)`` with a
    :class:`~oxigram.types.User` whose ``status`` is the new one.

    Use it on a client (``@app.on_user_status(...)``) to register the handler at
    once, or on the class (``@Client.on_user_status(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_user_status()
        async def status(client, user):
            print(user.id, user.status)
        ```
    """

    on_poll = _HybridDecorator(PollHandler)
    """Register a handler for changes to polls.

    The handler is called as ``async def handler(client, poll)`` with the
    :class:`~oxigram.types.Poll` after a change, such as new votes or the
    poll being closed.

    Use it on a client (``@app.on_poll(...)``) to register the handler at once,
    or on the class (``@Client.on_poll(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_poll()
        async def poll_changed(client, poll):
            print(poll.id, poll.total_voter_count)
        ```
    """

    on_chat_member_updated = _HybridDecorator(ChatMemberUpdatedHandler)
    """Register a handler for changes to chat members.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.ChatMemberUpdated` when a member joins or leaves a
    chat, or is promoted, restricted or banned, with the member's old and
    new state.

    Use it on a client (``@app.on_chat_member_updated(...)``) to register the
    handler at once, or on the class (``@Client.on_chat_member_updated(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_chat_member_updated()
        async def member_changed(client, update):
            print(update.chat.id, update.new_chat_member)
        ```
    """

    on_chat_join_request = _HybridDecorator(ChatJoinRequestHandler)
    """Register a handler for requests to join a chat.

    The handler is called as ``async def handler(client, request)`` with a
    :class:`~oxigram.types.ChatJoinRequest` when a user asks to join a chat
    the bot administers through an invite link that needs approval.

    Use it on a client (``@app.on_chat_join_request(...)``) to register the
    handler at once, or on the class (``@Client.on_chat_join_request(...)``) in
    a plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_chat_join_request()
        async def join_request(client, request):
            await request.approve()
        ```
    """

    on_chosen_inline_result = _HybridDecorator(ChosenInlineResultHandler)
    """Register a handler for inline results users pick.

    The handler is called as ``async def handler(client, result)`` with a
    :class:`~oxigram.types.ChosenInlineResult` when a user sends one of the
    bot's inline results. Telegram only sends these to bots that turned on
    inline feedback in @BotFather.

    Use it on a client (``@app.on_chosen_inline_result(...)``) to register the
    handler at once, or on the class (``@Client.on_chosen_inline_result(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_chosen_inline_result()
        async def chosen(client, result):
            print(result.from_user.id, "picked", result.result_id)
        ```
    """
    # past Pyrogram 2.0.106
    on_message_reaction = _HybridDecorator(MessageReactionUpdatedHandler)
    """Register a handler for users changing their reactions to messages.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.MessageReactionUpdated` holding the reactions
    before and after the change. Bots get these in chats they administer.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_message_reaction(...)``) to register the
    handler at once, or on the class (``@Client.on_message_reaction(...)``) in a
    plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_message_reaction()
        async def reacted(client, update):
            print(update.message_id, update.new_reaction)
        ```
    """

    on_message_reaction_count = _HybridDecorator(MessageReactionCountUpdatedHandler)
    """Register a handler for changes to the anonymous reaction counts of a message.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.MessageReactionCountUpdated` holding each
    reaction with its new count, for channel posts, whose reactions are
    anonymous.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_message_reaction_count(...)``) to register the
    handler at once, or on the class
    (``@Client.on_message_reaction_count(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_message_reaction_count()
        async def counts(client, update):
            print(update.message_id, update.reactions)
        ```
    """

    on_story = _HybridDecorator(StoryHandler)
    """Register a handler for stories being posted, edited or deleted.

    The handler is called as ``async def handler(client, story)`` with a
    :class:`~oxigram.types.Story` from a chat the account follows; a deleted
    story has ``is_deleted`` set and carries little more than its ``id``
    and ``chat``. User accounts only.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_story(...)``) to register the handler at once,
    or on the class (``@Client.on_story(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_story()
        async def story(client, story):
            print(story.chat.id, story.id)
        ```
    """

    on_stories_read = _HybridDecorator(StoriesReadHandler)
    """Register a handler for the account seeing a chat's stories.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.StoriesRead` when the account sees a chat's
    stories, up to ``max_id``, on any of its devices.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_stories_read(...)``) to register the handler
    at once, or on the class (``@Client.on_stories_read(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_stories_read()
        async def stories_read(client, update):
            print(update.chat.id, update.max_id)
        ```
    """

    on_story_reaction = _HybridDecorator(StoryReactionHandler)
    """Register a handler for reactions to stories.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.StoryReactionUpdated`: either the account reacted
    to a story (on another device), or someone reacted to one of the
    account's own stories.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_story_reaction(...)``) to register the handler
    at once, or on the class (``@Client.on_story_reaction(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_story_reaction()
        async def story_reaction(client, update):
            print(update.story_id, update.reaction)
        ```
    """

    on_stealth_mode = _HybridDecorator(StealthModeHandler)
    """Register a handler for changes to the account's story stealth mode.

    The handler is called as ``async def handler(client, stealth_mode)`` with
    a :class:`~oxigram.types.StealthMode` saying until when stealth mode is
    on and when it can be turned on again.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_stealth_mode(...)``) to register the handler
    at once, or on the class (``@Client.on_stealth_mode(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_stealth_mode()
        async def stealth(client, stealth_mode):
            print(stealth_mode.active_until_date)
        ```
    """

    on_business_connection = _HybridDecorator(BusinessConnectionHandler)
    """Register a handler for business accounts connecting or disconnecting the bot.

    The handler is called as ``async def handler(client, connection)`` with
    a :class:`~oxigram.types.BusinessConnection`; ``is_enabled`` is
    ``False`` once the account disconnected the bot.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_business_connection(...)``) to register the
    handler at once, or on the class (``@Client.on_business_connection(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_business_connection()
        async def connected(client, connection):
            print(connection.user.id, connection.is_enabled)
        ```
    """

    on_business_message = _HybridDecorator(BusinessMessageHandler)
    """Register a handler for new messages in a connected business account's chats.

    The handler is called as ``async def handler(client, message)`` with the
    :class:`~oxigram.types.Message`, whose ``business_connection_id`` names
    the connection. Business messages reach only this handler, never
    :attr:`~oxigram.Client.on_message`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_business_message(...)``) to register the
    handler at once, or on the class (``@Client.on_business_message(...)``) in a
    plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_business_message()
        async def business_message(client, message):
            print(message.business_connection_id, message.text)
        ```
    """

    on_edited_business_message = _HybridDecorator(EditedBusinessMessageHandler)
    """Register a handler for edited messages in a connected business account's chats.

    The handler is called as ``async def handler(client, message)`` with the
    edited :class:`~oxigram.types.Message`, whose ``business_connection_id``
    names the connection. They reach only this handler, never
    :attr:`~oxigram.Client.on_edited_message`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_edited_business_message(...)``) to register
    the handler at once, or on the class
    (``@Client.on_edited_business_message(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_edited_business_message()
        async def business_edit(client, message):
            print(message.id, message.text)
        ```
    """

    on_deleted_business_messages = _HybridDecorator(DeletedBusinessMessagesHandler)
    """Register a handler for messages deleted from a connected business account's chats.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.BusinessMessagesDeleted` naming the chat and the
    deleted message ids.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_deleted_business_messages(...)``) to register
    the handler at once, or on the class
    (``@Client.on_deleted_business_messages(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_deleted_business_messages()
        async def business_deleted(client, update):
            print(update.chat.id, update.message_ids)
        ```
    """

    on_chat_boost = _HybridDecorator(ChatBoostHandler)
    """Register a handler for boosts added to or changed in a chat the bot administers.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.ChatBoostUpdated` holding the chat and the
    :class:`~oxigram.types.ChatBoost`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_chat_boost(...)``) to register the handler at
    once, or on the class (``@Client.on_chat_boost(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_chat_boost()
        async def boosted(client, update):
            print(update.chat.id, update.boost.source)
        ```
    """

    on_removed_chat_boost = _HybridDecorator(RemovedChatBoostHandler)
    """Register a handler for boosts removed from a chat the bot administers.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.ChatBoostRemoved` naming the chat, the boost and
    where it came from.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_removed_chat_boost(...)``) to register the
    handler at once, or on the class (``@Client.on_removed_chat_boost(...)``) in
    a plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_removed_chat_boost()
        async def unboosted(client, update):
            print(update.chat.id, update.boost_id)
        ```
    """

    on_pre_checkout_query = _HybridDecorator(PreCheckoutQueryHandler)
    """Register a handler for payments awaiting the bot's confirmation.

    The handler is called as ``async def handler(client, query)`` with a
    :class:`~oxigram.types.PreCheckoutQuery`, which the bot must answer
    within 10 seconds with :meth:`~oxigram.types.PreCheckoutQuery.answer`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_pre_checkout_query(...)``) to register the
    handler at once, or on the class (``@Client.on_pre_checkout_query(...)``) in
    a plugin module, where :meth:`Client.load_plugins` finds it. The handler may
    also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_pre_checkout_query()
        async def checkout(client, query):
            await query.answer(True)
        ```
    """

    on_shipping_query = _HybridDecorator(ShippingQueryHandler)
    """Register a handler for shipping addresses entered for invoices with a flexible price.

    The handler is called as ``async def handler(client, query)`` with a
    :class:`~oxigram.types.ShippingQuery`, which the bot answers with the
    ways to ship there through :meth:`~oxigram.types.ShippingQuery.answer`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_shipping_query(...)``) to register the handler
    at once, or on the class (``@Client.on_shipping_query(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_shipping_query()
        async def shipping(client, query):
            await query.answer(False, error_message="We don't ship there")
        ```
    """

    on_purchased_paid_media = _HybridDecorator(PurchasedPaidMediaHandler)
    """Register a handler for users buying paid media the bot sent with a payload.

    The handler is called as ``async def handler(client, purchase)`` with a
    :class:`~oxigram.types.PaidMediaPurchased` naming the buyer and the
    payload.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_purchased_paid_media(...)``) to register the
    handler at once, or on the class (``@Client.on_purchased_paid_media(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_purchased_paid_media()
        async def purchased(client, purchase):
            print(purchase.from_user.id, purchase.paid_media_payload)
        ```
    """

    on_poll_answer = _HybridDecorator(PollAnswerHandler)
    """Register a handler for users changing their answers in non-anonymous polls.

    The handler is called as ``async def handler(client, answer)`` with a
    :class:`~oxigram.types.PollAnswer` naming the voter and the options they
    chose now. Bots get the votes in the polls they sent;
    :attr:`~oxigram.Client.on_poll` keeps getting the poll's new totals.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_poll_answer(...)``) to register the handler at
    once, or on the class (``@Client.on_poll_answer(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_poll_answer()
        async def voted(client, answer):
            print(answer.user.id, answer.option_ids)
        ```
    """

    on_managed_bot = _HybridDecorator(ManagedBotHandler)
    """Register a handler for new managed bots and changes to their token or owner.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.ManagedBotUpdated` naming the user who created
    the bot and the bot.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_managed_bot(...)``) to register the handler at
    once, or on the class (``@Client.on_managed_bot(...)``) in a plugin module,
    where :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_managed_bot()
        async def managed(client, update):
            print(update.user.id, update.bot.username)
        ```
    """

    on_subscription = _HybridDecorator(SubscriptionHandler)
    """Register a handler for changes to users' paid subscriptions to the bot.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.BotSubscriptionUpdated` with the subscription's
    new ``state``.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_subscription(...)``) to register the handler
    at once, or on the class (``@Client.on_subscription(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_subscription()
        async def subscription(client, update):
            print(update.user.id, update.state)
        ```
    """

    on_stopped_message_generation = _HybridDecorator(StoppedMessageGenerationHandler)
    """Register a handler for users asking the bot to stop generating a message.

    The handler is called as ``async def handler(client, update)`` with a
    :class:`~oxigram.types.MessageGenerationStopped` naming the chat and the
    draft to stop streaming.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_stopped_message_generation(...)``) to register
    the handler at once, or on the class
    (``@Client.on_stopped_message_generation(...)``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_stopped_message_generation()
        async def stop(client, update):
            print(update.chat.id, update.draft_id)
        ```
    """

    on_guest_message = _HybridDecorator(GuestMessageHandler)
    """Register a handler for messages that summon the bot in chats it is not in.

    The handler is called as ``async def handler(client, message)`` with the
    :class:`~oxigram.types.Message`, whose ``guest_query_id`` is the query
    to answer with :meth:`Client.answer_guest_query`, and whose
    ``reply_to_message`` is the message it replies to, when it replies to
    one. Guest messages reach only this handler, never
    :attr:`~oxigram.Client.on_message`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_guest_message(...)``) to register the handler
    at once, or on the class (``@Client.on_guest_message(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_guest_message()
        async def guest_message(client, message):
            await client.answer_guest_query(
                message.guest_query_id,
                InlineQueryResultArticle("Reply", InputTextMessageContent("Hi!")),
            )
        ```
    """

    on_widget_query = _HybridDecorator(WidgetQueryHandler)
    """Register a handler for queries from widgets in messages sent by or through the bot.

    The handler is called as ``async def handler(client, query)`` with a
    :class:`~oxigram.types.WidgetQuery`, which the bot answers within 15
    seconds with :meth:`~oxigram.types.WidgetQuery.answer`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_widget_query(...)``) to register the handler
    at once, or on the class (``@Client.on_widget_query(...)``) in a plugin
    module, where :meth:`Client.load_plugins` finds it. The handler may also be
    a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_widget_query()
        async def query(client, query):
            await query.answer('{"ok": true}')
        ```
    """

    on_shared_widget_query = _HybridDecorator(SharedWidgetQueryHandler)
    """Register a handler for queries from the bot's shared widgets in forwarded messages.

    The handler is called as ``async def handler(client, query)`` with a
    :class:`~oxigram.types.SharedWidgetQuery`, which the bot answers within
    15 seconds with :meth:`~oxigram.types.SharedWidgetQuery.answer`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_shared_widget_query(...)``) to register the
    handler at once, or on the class (``@Client.on_shared_widget_query(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_shared_widget_query()
        async def shared_query(client, query):
            await query.answer(query.widget_id)
        ```
    """

    on_profile_widget_query = _HybridDecorator(ProfileWidgetQueryHandler)
    """Register a handler for queries the bot's profile widget sends to it.

    The handler is called as ``async def handler(client, query)`` with a
    :class:`~oxigram.types.ProfileWidgetQuery`, which the bot answers within
    15 seconds with :meth:`~oxigram.types.ProfileWidgetQuery.answer`.

    New in oxigram (not in Pyrogram 2.0.106).

    Use it on a client (``@app.on_profile_widget_query(...)``) to register the
    handler at once, or on the class (``@Client.on_profile_widget_query(...)``)
    in a plugin module, where :meth:`Client.load_plugins` finds it. The handler
    may also be a plain function, which runs in the client's thread pool.

    Args:
        filters (Filter): Only updates these filters pass reach the handler; every
            update when left out.
        group (int): The handler group to register in. Groups run in ascending
            order, and in each group only the first handler whose filters
            pass gets the update (see :class:`~oxigram.errors.StopPropagation`
            and :class:`~oxigram.errors.ContinuePropagation`); ``0`` by
            default.

    Example:
        ```python
        @app.on_profile_widget_query()
        async def profile_query(client, query):
            await query.answer(query.data.upper())
        ```
    """

    on_disconnect = _DisconnectHybridDecorator()
    """Register a handler called when the client disconnects.

    The handler is called as ``async def handler(client)`` once the client
    disconnects, when it stops; dropped connections are reconnected on their
    own and don't call it. A client has one disconnect handler: registering
    another replaces it.

    Use it on a client (``@app.on_disconnect()``), or on the class
    (``@Client.on_disconnect()``) in a plugin module, where
    :meth:`Client.load_plugins` finds it. The handler may also be a plain
    function.

    The decorator takes no arguments.

    Example:
        ```python
        @app.on_disconnect()
        async def disconnected(client):
            print("Disconnected")
        ```
    """
