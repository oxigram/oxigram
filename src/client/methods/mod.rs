//! One file per `#[pymethods]` method of `PyClient`, each in its own impl
//! block (pyo3's `multiple-pymethods` collects them). Method files share
//! the imports below through `use super::*;`.

mod accept_terms_of_service;
mod activate_stealth_mode;
mod add_chat_members;
mod add_contact;
mod add_sticker_to_set;
mod answer_callback_query;
mod answer_guest_query;
mod answer_inline_query;
mod answer_pre_checkout_query;
mod answer_shipping_query;
mod answer_web_app_query;
mod answer_widget_query;
mod append_todo_list;
mod apply_boost;
mod approve_suggested_post;
mod ban_chat_member;
mod block_user;
mod can_send_story;
mod change_sticker;
mod check_chat_invite;
mod check_folder_invite_link;
mod check_password;
mod convert_gift_to_stars;
mod create_channel;
mod create_chat_invite_link;
mod create_folder_invite_link;
mod create_forum_topic;
mod create_group;
mod create_invoice_link;
mod create_new_sticker_set;
mod create_story_album;
mod decline_suggested_post;
mod delete_bot_commands;
mod delete_business_account_gift;
mod delete_business_messages;
mod delete_channel;
mod delete_chat_admin_invite_links;
mod delete_chat_invite_link;
mod delete_chat_photo;
mod delete_contacts;
mod delete_ephemeral_message;
mod delete_folder_invite_link;
mod delete_forum_topic;
mod delete_messages;
mod delete_participant_reaction;
mod delete_participant_reactions;
mod delete_profile_photos;
mod delete_quick_reply;
mod delete_saved_history;
mod delete_sticker_from_set;
mod delete_sticker_set;
mod delete_stories;
mod delete_story_album;
mod delete_user_history;
mod download_chunk;
mod download_media;
mod edit_bot_access_settings;
mod edit_chat_invite_link;
mod edit_chat_participant_rank;
mod edit_ephemeral_message_caption;
mod edit_ephemeral_message_media;
mod edit_ephemeral_message_reply_markup;
mod edit_ephemeral_message_text;
mod edit_folder_invite_link;
mod edit_forum_topic;
mod edit_inline_message;
mod edit_inline_widget_data;
mod edit_message_checklist;
mod edit_message_live_location;
mod edit_message_media;
mod edit_message_reply_markup;
mod edit_message_text;
mod edit_message_widget_data;
mod edit_profile_widget_chat_data;
mod edit_profile_widget_data;
mod edit_star_subscription;
mod edit_story;
mod edit_user_star_subscription;
mod edit_widget_data;
mod export_bot_token;
mod export_chat_invite_link;
mod export_session;
mod export_story_link;
mod forward_messages;
mod get_album_stories_page;
mod get_all_stories_page;
mod get_available_gifts;
mod get_available_reactions;
mod get_birthdays;
mod get_boosts;
mod get_boosts_status;
mod get_bot_access_settings;
mod get_bot_commands;
mod get_bot_default_privileges;
mod get_bot_info;
mod get_business_connection;
mod get_chat;
mod get_chat_admin_invite_links;
mod get_chat_admins_with_invite_links;
mod get_chat_event_log;
mod get_chat_history;
mod get_chat_history_count;
mod get_chat_invite_importers;
mod get_chat_invite_link;
mod get_chat_member;
mod get_chat_members;
mod get_chat_members_count;
mod get_chat_menu_button;
mod get_chat_online_count;
mod get_chat_photos_count;
mod get_chats_to_send_stories;
mod get_common_chats;
mod get_connected_bots;
mod get_contacts;
mod get_custom_emoji_stickers;
mod get_default_emoji_statuses;
mod get_dialogs;
mod get_dialogs_count;
mod get_discussion_message;
mod get_discussion_replies;
mod get_fact_checks;
mod get_folder_invite_links;
mod get_folders;
mod get_forum_topic_icon_stickers;
mod get_forum_topics;
mod get_forum_topics_by_id;
mod get_game_high_scores;
mod get_giveaway_info;
mod get_global_privacy_settings;
mod get_me;
mod get_message_reactors;
mod get_message_read_date;
mod get_messages;
mod get_my_boosts;
mod get_my_star_balance;
mod get_nearby_chats;
mod get_owned_gifts;
mod get_password_hint;
mod get_peer_stories;
mod get_personal_channel_history;
mod get_privacy;
mod get_quick_replies;
mod get_quick_reply_messages;
mod get_resale_gifts;
mod get_saved_dialogs;
mod get_saved_history;
mod get_saved_reaction_tags;
mod get_send_as_chats;
mod get_share_theme_backdrops;
mod get_similar_channels;
mod get_star_subscriptions;
mod get_star_transactions;
mod get_sticker_set;
mod get_sticker_set_name;
mod get_stories_by_id;
mod get_stories_max_ids;
mod get_stories_page;
mod get_stories_views;
mod get_story_albums;
mod get_story_reactions_page;
mod get_story_views_page;
mod get_unique_gift;
mod get_user_chat_boosts;
mod get_user_photos;
mod get_user_profile_audios;
mod get_users;
mod gift_premium_subscription;
mod hide_all_chat_join_requests;
mod hide_chat_join_request;
mod increment_story_views;
mod ingest_raw_peers;
mod invite_users_to_bot;
mod is_authorized;
mod join_chat;
mod join_folder;
mod leave_chat;
mod leave_folder;
mod mark_chat_unread;
mod new;
mod next_update;
mod pin_chat_message;
mod promote_chat_member;
mod raw_invoke;
mod read_business_message;
mod read_chat_history;
mod read_stories;
mod recover_password;
mod refund_star_payment;
mod remove_business_account_profile_photo;
mod remove_my_profile_photo;
mod rename_quick_reply;
mod reorder_folders;
mod reorder_story_albums;
mod reorder_usernames;
mod replace_sticker_in_set;
mod report_stories;
mod request_web_view_button;
mod resend_code;
mod resolve_peer;
mod resolve_username;
mod restrict_chat_member;
mod save_file;
mod save_gift;
mod save_prepared_inline_message;
mod search_global;
mod search_messages;
mod search_posts;
mod search_stories_page;
mod send_animation;
mod send_audio;
mod send_cached_media;
mod send_chat_action;
mod send_checklist;
mod send_code;
mod send_contact;
mod send_dice;
mod send_document;
mod send_game;
mod send_gift;
mod send_invoice;
mod send_live_photo;
mod send_location;
mod send_media_group;
mod send_message;
mod send_message_draft;
mod send_paid_media;
mod send_paid_reaction;
mod send_photo;
mod send_poll;
mod send_reaction;
mod send_recovery_code;
mod send_resold_gift;
mod send_rich_message;
mod send_rich_message_draft;
mod send_sticker;
mod send_story;
mod send_story_message;
mod send_story_reaction;
mod send_venue;
mod send_video;
mod send_video_note;
mod send_voice;
mod send_vote;
mod send_widget;
mod set_administrator_title;
mod set_birthdate;
mod set_bot_commands;
mod set_bot_default_privileges;
mod set_bot_info;
mod set_bot_settings;
mod set_business_account_bio;
mod set_business_account_gift_settings;
mod set_business_account_name;
mod set_business_account_profile_photo;
mod set_business_account_username;
mod set_business_away_message;
mod set_business_greeting_message;
mod set_business_intro;
mod set_business_location;
mod set_business_opening_hours;
mod set_chat_description;
mod set_chat_emoji_status;
mod set_chat_menu_button;
mod set_chat_permissions;
mod set_chat_photo;
mod set_chat_protected_content;
mod set_chat_sticker_set;
mod set_chat_title;
mod set_chat_username;
mod set_chats_folder;
mod set_custom_emoji_sticker_set_thumbnail;
mod set_custom_verification;
mod set_emoji_status;
mod set_game_score;
mod set_gift_resale_price;
mod set_global_privacy_settings;
mod set_join_chat_results;
mod set_my_profile_photo;
mod set_passport_data_errors;
mod set_personal_chat;
mod set_privacy;
mod set_profile_photo;
mod set_saved_reaction_tag_title;
mod set_send_as_chat;
mod set_slow_mode;
mod set_sticker_position_in_set;
mod set_sticker_set_thumbnail;
mod set_sticker_set_title;
mod set_user_emoji_status;
mod set_username;
mod sign_in_bot;
mod sign_in_user;
mod sign_out;
mod sign_up;
mod start_updates;
mod stop;
mod stop_message_live_location;
mod stop_poll;
mod toggle_all_stories_hidden;
mod toggle_peer_stories_hidden;
mod toggle_stories_pinned;
mod toggle_stories_pinned_to_top;
mod toggle_todo_completed;
mod toggle_username;
mod transcribe_audio;
mod transfer_business_account_stars;
mod transfer_gift;
mod translate_messages;
mod translate_text;
mod unban_chat_member;
mod unpin_all_chat_messages;
mod unpin_chat_message;
mod update_chat_color;
mod update_color;
mod update_connected_bot;
mod update_folder;
mod update_profile;
mod update_story_album;
mod upgrade_gift;
mod upload_sticker_file;

use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use grammers_client::InvocationError;
use grammers_client::client::{Client, PasswordToken};
use grammers_client::peer::{Peer, User};
use grammers_client::sender::{AutoSleep, ConnectionParams, SenderPool, UpdatesConfiguration};
use grammers_client::update::Update;
use grammers_session::Session as _;
use grammers_session::types::{PeerId, PeerKind};
use grammers_tl_types as tl;
use grammers_tl_types::Serializable as _;
use pyo3::prelude::*;
use pyo3::types::{PyAny, PyBytes, PyDict, PyString};
use serde_json::{Value, json};
use tokio::sync::oneshot;

use crate::client::PyClient;
use crate::client::account::{
    AwayMessageArg, BusinessBotRightsArg, BusinessRecipientsArg, GlobalPrivacyArg,
    GreetingMessageArg, OpeningHoursArg, PrivacyRuleArg, input_privacy_key,
};
use crate::client::admin::{
    Permissions, Privileges, admin_rights_from_privileges, all_allowed_banned_rights,
    banned_rights_from_permissions, edit_admin_raw, edit_banned_raw, no_admin_rights,
};
use crate::client::auth::{complete_user_login, sent_code_json};
use crate::client::bots::{
    BotCommandArg, CommandScopeArg, MenuButtonArg, command_scope, menu_button, menu_button_json,
};
use crate::client::bridge::{
    Arg, Schema, config_err, err_payload, invocation_payload, native_task_panic, peer_id_invalid,
    rpc_payload_name, to_py_err,
};
use crate::client::downloads::{DownloadOutcome, download_location};
use crate::client::ephemeral::{EphemeralEdit, edit_ephemeral, send_ephemeral};
use crate::client::folders::FolderArg;
use crate::client::gifts::{AcceptedGiftTypesArg, GiftFilters, text_with_entities};
use crate::client::inline_results::{InlineResultArg, ResultSpec};
use crate::client::markup::{ReplyMarkupArg, tl_reply_markup};
use crate::client::media::{
    EditMedia, InputMediaArg, MediaFields, MediaInput, MediaKind, MediaSend, VideoStart,
    classify_live_photo, file_id_media, input_document_media, input_photo_media, live_photo_video,
    send_media_and_echo, set_live_photo, upload_local, uploaded_media,
};
use crate::client::messaging::{
    Caption, Entity, LiveLocation, SendOptions, SendOptionsArg, WebPageArg, edit_live_location,
    generate_random_id, input_geo_point, messages_filter, patch_short_sent_chat,
    resolve_mention_entities, resolve_mentions, tag_business, tl_entities, web_page_media,
};
use crate::client::passport::PassportErrorArg;
use crate::client::peers::{decode_peer_lists, input_peer_json, updates_peer_lists};
use crate::client::stickers::{
    MaskPositionArg, StickerFormat, StickerItemArg, short_name_set, sticker_document,
};
use crate::client::stories::{
    AreaArg, Areas, Privacy, ReactionArg, StoryMedia, music_from_file_id, tl_reactions,
};
use crate::client::updates::{PendingUpdate, StreamGuard, UpdateTask, peer_map_lists};
use crate::convert::{
    MEDIA_KIND_LIVE_PHOTO, MEDIA_KIND_WEB_PAGE, admin_rights_json, admin_with_invites_json,
    all_stories_json, available_gifts_json, boosts_page_json, boosts_status_json,
    business_connection_from_updates, channel_full_info_fields, channel_member_json,
    chat_event_json, chat_full_info_fields, chat_joiner_json, chat_member_json,
    chat_reactions_json, connected_bots_json, contact_birthdays_json, custom_emoji_sticker_json,
    dialog_json, edited_message_json, emoji_status_json, entities_value, exported_invite_json,
    fact_check_json, first_new_message_json, folder_input_peers, folder_invite_json,
    folder_invite_link_json, folders_json, forum_topics_page_json, found_stories_json,
    giveaway_info_json, global_privacy_settings_json, invite_link_json, message_reactors_json,
    messages_envelope_parts, messages_page_json, my_boosts_json, new_messages_json,
    owned_gifts_json, pack_inline_message_id, peer_from_marked, peer_json, peer_stories_json,
    photo_json_from_photo, privacy_rules_json, profile_audios_json, quick_replies_json,
    raw_message_json, raw_user_json, report_result_json, resale_gifts_json, saved_dialogs_json,
    saved_reaction_tags_json, sent_message_json, share_theme_backdrops_json,
    star_subscriptions_json, sticker_file_json, sticker_set_json, stories_page_json,
    stories_views_json, story_album_json, story_albums_json, story_reactions_page_json,
    story_views_page_json, transcribed_audio_json, translated_texts_json, unique_star_gift_json,
    unpack_inline_message_id, update_json, updates_edited_message_json, updates_poll_json,
    updates_stealth_mode_json, updates_story_json, user_chat_boosts_json, user_full_info_fields,
    user_json, value_to_pyobject,
};
use crate::file_id::{
    FILE_TYPE_ANIMATION, FILE_TYPE_PHOTO, unpack_file_id_of_type, unpack_sendable_file_id,
};
use crate::runtime::runtime;
