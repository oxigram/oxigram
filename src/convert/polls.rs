//! Polls past Pyrogram 2.0.106: the fields Telegram added to poll options,
//! and the poll-option-added and poll-option-deleted service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::checklists::{peer_user_or_chat, text_with_entities};
use super::media::media_object_fields;
use crate::file_id::b64_urlsafe_encode;

/// The kinds of media a poll, its quiz explanation or an option can hold
/// (the Bot API's `PollMedia`), besides links.
const POLL_MEDIA_KINDS: [&str; 9] = [
    "animation",
    "audio",
    "document",
    "live_photo",
    "location",
    "photo",
    "sticker",
    "venue",
    "video",
];

/// Media attached to a poll, its quiz explanation or one of its options, as
/// schema `PollMedia`: one field named after its kind, holding the object
/// `Message` has for it, or `link` (`{"url"}`) for a link. `null` for media
/// a poll can't hold.
pub(crate) fn poll_media_object(
    media: &tl::enums::MessageMedia,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    if let tl::enums::MessageMedia::WebPage(w) = media {
        let url = match &w.webpage {
            tl::enums::WebPage::Page(page) => Some(&page.url),
            tl::enums::WebPage::Empty(page) => page.url.as_ref(),
            tl::enums::WebPage::Pending(page) => page.url.as_ref(),
            tl::enums::WebPage::NotModified(_) => None,
        };
        return url.map_or(Value::Null, |url| json!({"link": {"url": url}}));
    }
    let mut fields = media_object_fields(Some(media), users, chats);
    match fields.get("media") {
        Some(Value::String(kind)) if POLL_MEDIA_KINDS.contains(&kind.as_str()) => {
            let kind = kind.clone();
            let value = fields.remove(&kind).unwrap_or(Value::Null);
            json!({ kind: value })
        }
        _ => Value::Null,
    }
}

/// A poll option's identifier bytes as the string oxigram hands out
/// (`persistent_id`, `reply_to_poll_option_id`): URL-safe base64 without
/// padding, as Pyrogram's `PollOption.data` is in JSON.
pub(crate) fn option_persistent_id(option: &[u8]) -> String {
    b64_urlsafe_encode(option)
}

/// The fields of a received `pollAnswer` past Pyrogram's `text` and `data`:
/// `text_entities`, `persistent_id`, and who added the option, and when.
pub(crate) fn answer_extra_fields(
    answer: &tl::types::PollAnswer,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> serde_json::Map<String, Value> {
    let (_, text_entities) = text_with_entities(&answer.text);
    let (user, chat) = answer
        .added_by
        .as_ref()
        .map_or((Value::Null, Value::Null), |peer| {
            peer_user_or_chat(peer, users, chats)
        });
    let added = answer.added_by.is_some();
    let value = json!({
        "media": answer.media.as_ref().map(|media| poll_media_object(media, users, chats)),
        "text_entities": text_entities,
        "persistent_id": option_persistent_id(&answer.option),
        "added_by_user": user,
        "added_by_chat": chat,
        "addition_date": if added { answer.date } else { None },
    });
    let Value::Object(map) = value else {
        unreachable!("built as an object")
    };
    map
}

/// An added or deleted option as its service message value.
fn option_change_json(answer: &tl::enums::PollAnswer) -> Value {
    let (text, entities, option) = match answer {
        tl::enums::PollAnswer::Answer(a) => {
            let (text, entities) = text_with_entities(&a.text);
            (text, entities, json!(option_persistent_id(&a.option)))
        }
        // Send-only, but the action's type allows it.
        tl::enums::PollAnswer::InputPollAnswer(a) => {
            let (text, entities) = text_with_entities(&a.text);
            (text, entities, Value::Null)
        }
    };
    json!({
        "option_persistent_id": option,
        "option_text": text,
        "option_text_entities": entities,
    })
}

/// The `(service kind, value)` of a poll option action.
pub(crate) fn action_fields(action: &tl::enums::MessageAction) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        A::PollAppendAnswer(a) => ("poll_option_added", option_change_json(&a.answer)),
        A::PollDeleteAnswer(a) => ("poll_option_deleted", option_change_json(&a.answer)),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn answer(added_by: Option<tl::enums::Peer>) -> tl::types::PollAnswer {
        tl::types::PollAnswer {
            text: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                text: "Tea".into(),
                entities: vec![tl::enums::MessageEntity::Italic(
                    tl::types::MessageEntityItalic {
                        offset: 0,
                        length: 3,
                    },
                )],
            }),
            option: b"7".to_vec(),
            media: None,
            date: added_by.as_ref().map(|_| 100),
            added_by,
        }
    }

    #[test]
    fn option_fields() {
        let peer = tl::enums::Peer::User(tl::types::PeerUser { user_id: 7 });
        let map = answer_extra_fields(&answer(Some(peer)), &[], &[]);
        assert_eq!(map["persistent_id"], "Nw");
        assert_eq!(map["text_entities"][0]["type"], "italic");
        assert_eq!(map["added_by_user"]["id"], 7);
        assert_eq!(map["added_by_chat"], Value::Null);
        assert_eq!(map["addition_date"], 100);

        let map = answer_extra_fields(&answer(None), &[], &[]);
        assert_eq!(map["added_by_user"], Value::Null);
        assert_eq!(map["addition_date"], Value::Null);
    }

    #[test]
    fn option_services() {
        let added =
            tl::enums::MessageAction::PollAppendAnswer(tl::types::MessageActionPollAppendAnswer {
                answer: tl::enums::PollAnswer::Answer(answer(None)),
            });
        let (kind, value) = action_fields(&added).unwrap();
        assert_eq!(kind, "poll_option_added");
        assert_eq!(value["option_persistent_id"], "Nw");
        assert_eq!(value["option_text"], "Tea");
        assert_eq!(value["option_text_entities"][0]["type"], "italic");
        let deleted =
            tl::enums::MessageAction::PollDeleteAnswer(tl::types::MessageActionPollDeleteAnswer {
                answer: tl::enums::PollAnswer::Answer(answer(None)),
            });
        assert_eq!(action_fields(&deleted).unwrap().0, "poll_option_deleted");
    }
}
