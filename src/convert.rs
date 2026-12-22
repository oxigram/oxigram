//! Pure translation from grammers/TL types to schema JSON, unit-testable
//! without a Telegram connection.

use pyo3::prelude::*;
use pyo3::types::PyDict;
use serde_json::{Value, json};

mod account;
mod admin_log;
mod boosts;
mod bot_services;
mod business;
mod chat_events;
mod chats;
mod checklists;
mod entities;
mod ephemeral;
mod folders;
mod forum;
mod full_chat;
mod gifts;
mod giveaways;
mod invites;
mod markup;
mod media;
mod media_extras;
mod members;
mod messages;
mod origin;
mod passport;
mod payments;
mod polls;
mod profile;
mod queries;
mod reactions;
mod reading;
mod rich_messages;
mod saved;
mod share_themes;
mod shared_peers;
mod stars;
mod stickers;
mod stories;
mod suggested_posts;
#[cfg(test)]
pub(crate) mod tests;
mod updates;
mod widgets;

pub(crate) use chats::*;
pub(crate) use entities::*;
pub(crate) use markup::*;
pub(crate) use media::*;
pub(crate) use members::*;
pub(crate) use messages::*;
pub(crate) use queries::*;
pub(crate) use updates::*;

pub(crate) use account::{
    connected_bots_json, contact_birthdays_json, global_privacy_settings_json, privacy_rules_json,
    quick_replies_json,
};
pub(crate) use admin_log::chat_event_json;
pub(crate) use boosts::{
    boosts_page_json, boosts_status_json, my_boosts_json, user_chat_boosts_json,
};
pub(crate) use business::business_connection_from_updates;
pub(crate) use folders::{
    folder_input_peers, folder_invite_json, folder_invite_link_json, folders_json,
};
pub(crate) use forum::forum_topics_page_json;
pub(crate) use full_chat::{
    channel_full_info_fields, chat_full_info_fields, profile_audios_json, user_full_info_fields,
};
pub(crate) use profile::emoji_status_json;
pub(crate) use reactions::chat_reactions_json;
pub(crate) use reading::{
    fact_check_json, message_reactors_json, transcribed_audio_json, translated_texts_json,
};
pub(crate) use rich_messages::ordered_list_label;
pub(crate) use saved::{saved_dialogs_json, saved_reaction_tags_json};
pub(crate) use share_themes::share_theme_backdrops_json;
pub(crate) use stories::{
    all_stories_json, found_stories_json, peer_stories_json, report_result_json, stories_page_json,
    stories_views_json, story_album_json, story_albums_json, story_reactions_page_json,
    story_views_page_json, updates_stealth_mode_json, updates_story_json,
};

pub(crate) use checklists::MEDIA_KIND_CHECKLIST;
pub(crate) use ephemeral::sent_ephemeral_message_json;
pub(crate) use gifts::{
    available_gifts_json, owned_gifts_json, resale_gifts_json, unique_star_gift_json,
};
pub(crate) use giveaways::giveaway_info_json;
pub(crate) use media_extras::MEDIA_KIND_LIVE_PHOTO;
pub(crate) use payments::{MEDIA_KIND_INVOICE, MEDIA_KIND_PAID_MEDIA};
pub(crate) use stars::{star_amount_json, star_subscriptions_json, star_transactions_json};
pub(crate) use stickers::{sticker_file_json, sticker_set_json};
pub(crate) use widgets::MEDIA_KIND_WIDGET;

pub(crate) use invites::{
    admin_with_invites_json, chat_joiner_json, exported_invite_json, invite_link_json,
};

pub(crate) const SCHEMA_VERSION: i32 = 1;

// `Message.media` values (Pyrogram's `MessageMediaType`). Live locations
// (`messageMediaGeoLive`) are left unparsed, as in Pyrogram.
pub(crate) const MEDIA_KIND_PHOTO: &str = "photo";
pub(crate) const MEDIA_KIND_WEB_PAGE: &str = "web_page";
pub(crate) const MEDIA_KIND_VIDEO: &str = "video";
pub(crate) const MEDIA_KIND_VOICE: &str = "voice";
pub(crate) const MEDIA_KIND_AUDIO: &str = "audio";
pub(crate) const MEDIA_KIND_ANIMATION: &str = "animation";
pub(crate) const MEDIA_KIND_DOCUMENT: &str = "document";
pub(crate) const MEDIA_KIND_STICKER: &str = "sticker";
pub(crate) const MEDIA_KIND_VIDEO_NOTE: &str = "video_note";
pub(crate) const MEDIA_KIND_POLL: &str = "poll";
pub(crate) const MEDIA_KIND_LOCATION: &str = "location";
pub(crate) const MEDIA_KIND_VENUE: &str = "venue";
pub(crate) const MEDIA_KIND_CONTACT: &str = "contact";
pub(crate) const MEDIA_KIND_DICE: &str = "dice";
pub(crate) const MEDIA_KIND_GAME: &str = "game";
/// Past Pyrogram 2.0.106: a story shared in a chat.
pub(crate) const MEDIA_KIND_STORY: &str = "story";

pub(crate) fn versioned(mut v: Value) -> Value {
    if let Value::Object(map) = &mut v {
        map.insert("v".into(), json!(SCHEMA_VERSION));
    }
    v
}

/// An update's envelope as a dict. The null fields of its message, and of
/// that message's chat and senders, are left out: most of them are null, and
/// `Message._from_dict` reads a missing key as `None`. Every other object
/// keeps its nulls, which some types tell from a missing key.
pub(crate) fn envelope_to_pyobject<'py>(
    py: Python<'py>,
    envelope: &Value,
) -> PyResult<Bound<'py, PyDict>> {
    let dict = PyDict::new(py);
    for (key, value) in envelope.as_object().into_iter().flatten() {
        match value {
            Value::Object(message) if key == "message" => {
                dict.set_item(key, message_to_pyobject(py, message)?)?;
            }
            _ => dict.set_item(key, value_to_pyobject(py, value)?)?,
        }
    }
    Ok(dict)
}

fn message_to_pyobject<'py>(
    py: Python<'py>,
    message: &serde_json::Map<String, Value>,
) -> PyResult<Bound<'py, PyDict>> {
    let dict = PyDict::new(py);
    for (key, value) in message {
        match value {
            Value::Null => {}
            Value::Object(peer) if matches!(key.as_str(), "chat" | "from_user" | "sender_chat") => {
                let fields = PyDict::new(py);
                for (key, value) in peer.iter().filter(|(_, value)| !value.is_null()) {
                    fields.set_item(key, value_to_pyobject(py, value)?)?;
                }
                dict.set_item(key, fields)?;
            }
            _ => dict.set_item(key, value_to_pyobject(py, value)?)?,
        }
    }
    Ok(dict)
}

/// Convert a schema `Value` tree to Python objects (what `Schema` and
/// `next_updates` hand back, skipping a JSON round trip).
pub(crate) fn value_to_pyobject(py: Python<'_>, value: &Value) -> PyResult<Py<PyAny>> {
    use pyo3::conversion::IntoPyObjectExt;

    match value {
        Value::Null => Ok(py.None()),
        Value::Bool(b) => b.into_py_any(py),
        Value::Number(number) => match (number.as_i64(), number.as_u64()) {
            (Some(int), _) => int.into_py_any(py),
            (_, Some(uint)) => uint.into_py_any(py),
            _ => number.as_f64().unwrap_or_default().into_py_any(py),
        },
        Value::String(text) => text.into_py_any(py),
        Value::Array(items) => {
            let entries = items
                .iter()
                .map(|item| value_to_pyobject(py, item))
                .collect::<PyResult<Vec<_>>>()?;
            pyo3::types::PyList::new(py, entries)?.into_py_any(py)
        }
        Value::Object(map) => {
            let dict = PyDict::new(py);
            for (key, item) in map {
                dict.set_item(key, value_to_pyobject(py, item)?)?;
            }
            dict.into_py_any(py)
        }
    }
}
