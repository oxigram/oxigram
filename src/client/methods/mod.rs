//! One file per `#[pymethods]` method of `PyClient`.
//!
//! pyo3 collects every `#[pymethods]` impl block (via `inventory`), so
//! methods may live in as many files as the crate likes; each file here
//! holds exactly one method — its doc comment, `#[pyo3]` signature
//! attributes and body — in its own impl block. The shared import surface
//! lives in this `mod.rs` (every method file starts with `use super::*;`),
//! so each file stays a thin, method-only leaf.

mod answer_callback_query;
mod answer_inline_query;
mod ban_chat_member;
mod check_password;
mod delete_messages;
mod download_chunk;
mod download_media;
mod edit_message_media;
mod edit_message_reply_markup;
mod edit_message_text;
mod get_chat;
mod get_chat_history;
mod get_chat_history_count;
mod get_chat_member;
mod get_chat_members;
mod get_chat_members_count;
mod get_dialogs;
mod get_dialogs_count;
mod get_me;
mod get_messages;
mod get_password_hint;
mod get_users;
mod is_authorized;
mod new;
mod next_update;
mod pin_chat_message;
mod promote_chat_member;
mod raw_invoke;
mod resolve_peer;
mod resolve_username;
mod restrict_chat_member;
mod send_animation;
mod send_audio;
mod send_cached_media;
mod send_chat_action;
mod send_code;
mod send_contact;
mod send_dice;
mod send_document;
mod send_game;
mod send_location;
mod send_media_group;
mod send_message;
mod send_photo;
mod send_poll;
mod send_reaction;
mod send_sticker;
mod send_venue;
mod send_video;
mod send_video_note;
mod send_voice;
mod sign_in_bot;
mod sign_in_user;
mod sign_out;
mod start_updates;
mod stop;
mod unban_chat_member;
mod unpin_all_chat_messages;
mod unpin_chat_message;

use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use grammers_client::client::{Client, PasswordToken, UpdateStream, UpdatesConfiguration};
use grammers_client::message::InputMessage;
use grammers_client::peer::{Peer, User};
use grammers_client::sender::SenderPool;
use grammers_client::update::{Article, Update};
use grammers_client::InvocationError;
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerId, PeerKind, PeerRef};
use grammers_session::Session as _;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use pyo3::types::{PyAny, PyBytes, PyString};
use serde_json::{json, Value};
use tokio::sync::oneshot;

use crate::client::admin::{all_allowed_banned_rights, edit_admin_raw, edit_banned_raw};
use crate::client::auth::{complete_user_login, sent_code_type};
use crate::client::bridge::{
    config_err, config_err_raw, err_payload, invocation_payload, native_task_panic,
    peer_id_invalid, rpc_payload_name, to_py_err, CoreResult, PeerRefs,
};
use crate::client::downloads::{download_location, DownloadOutcome};
use crate::client::media::{
    send_media_and_echo, uploaded_document, uploaded_photo, uploaded_thumb, MediaInput, MediaKind,
};
use crate::client::messaging::{
    entities_from_json, generate_random_id, input_reply_to, parse_text, patch_short_sent_chat,
    raw_reply_markup_from_json, resolve_mention_entities,
};
use crate::client::peers::{
    cache_full_peer, collect_refs, ingest_peers, ingest_updates, input_peer_json, peer_to_ref,
    resolve_peer_obj, resolve_peer_raw, resolve_ref, wire_peers,
};
use crate::client::updates::StreamGuard;
use crate::client::PyClient;
use crate::convert::{
    channel_member_json, chat_member_json, dialog_json, edited_message_json,
    messages_envelope_parts, peer_json, raw_message_json, sent_message_json, update_json,
    user_json, value_to_pyobject,
};
use crate::file_id::{
    unpack_document_file_id, unpack_photo_file_id, unpack_sendable_file_id, FILE_TYPE_ANIMATION,
    FILE_TYPE_AUDIO, FILE_TYPE_DOCUMENT, FILE_TYPE_PHOTO, FILE_TYPE_STICKER, FILE_TYPE_VIDEO,
    FILE_TYPE_VIDEO_NOTE, FILE_TYPE_VOICE,
};
use crate::runtime::runtime;
