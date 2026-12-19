//! Send-path helpers shared by every `messages.*` send/edit: reply-markup
//! decoding, random ids, reply references, the entity-list bridge,
//! mention-name entity fix-ups and the short-sent private-send chat patch.

use std::collections::HashMap;
use std::sync::atomic::{AtomicI64, Ordering};
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};

use grammers_client::client::Client;
use grammers_client::peer::Peer;
use grammers_session::storages::SqliteSession;
use grammers_session::types::PeerId;
// `SqliteSession`'s `peer` — the same call grammers' high-level methods
// make against the session.
use grammers_session::Session as _;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::Value;

use crate::client::bridge::config_err;
use crate::client::peers::resolve_peer_obj;
use crate::convert::{chat_json_stub, peer_json};

/// Build the raw inline keyboard for direct `invoke` calls from the JSON
/// form the Python layer sends — the same wire format grammers'
/// `Button`s produce (data buttons are `keyboardButtonCallback`, url buttons
/// are `keyboardButtonUrl`).
pub(crate) fn raw_reply_markup_from_json(markup: Option<&str>) -> Option<tl::enums::ReplyMarkup> {
    let value: Value = serde_json::from_str(markup?).ok()?;
    let rows = value.as_array()?;

    let mut tl_rows: Vec<tl::enums::KeyboardButtonRow> = Vec::with_capacity(rows.len());
    for row in rows {
        let row = row.as_array()?;
        let mut buttons = Vec::with_capacity(row.len());
        for button in row {
            let text = button.get("text").and_then(Value::as_str)?;
            let data = button.get("callback_data").and_then(Value::as_str);
            let url = button.get("url").and_then(Value::as_str);
            buttons.push(match (data, url) {
                (Some(data), _) => {
                    tl::enums::KeyboardButton::Callback(tl::types::KeyboardButtonCallback {
                        requires_password: false,
                        style: None,
                        text: text.to_string(),
                        data: data.as_bytes().to_vec(),
                    })
                }
                (_, Some(url)) => tl::enums::KeyboardButton::Url(tl::types::KeyboardButtonUrl {
                    style: None,
                    text: text.to_string(),
                    url: url.to_string(),
                }),
                (None, None) => return None,
            });
        }
        tl_rows.push(tl::enums::KeyboardButtonRow::Row(
            tl::types::KeyboardButtonRow { buttons },
        ));
    }

    Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(
        tl::types::ReplyInlineMarkup { rows: tl_rows },
    ))
}

/// The delivery flags every `messages.send*` takes.
#[derive(Clone, Copy)]
pub(crate) struct SendOptions {
    /// Deliver without a notification (`disable_notification`).
    pub silent: bool,
    /// Schedule the message for this unix time instead of sending it now.
    pub schedule_date: Option<i32>,
    /// Forbid forwarding and saving (`protect_content`).
    pub noforwards: bool,
}

/// Generate a "random" id for a message send, the same way grammers does:
/// a nanosecond timestamp seeds an atomic counter, which then increments.
pub(crate) fn generate_random_id() -> i64 {
    // This atomic isn't for anything critical, just to generate unique IDs
    // without locks; Telegram only needs ids unique within this session.
    static LAST_ID: AtomicI64 = AtomicI64::new(0);

    while LAST_ID.load(Ordering::SeqCst) == 0 {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system time is before epoch")
            .as_nanos() as i64;

        if LAST_ID
            .compare_exchange(0, now, Ordering::SeqCst, Ordering::SeqCst)
            .is_err()
        {
            std::thread::yield_now();
        }
    }

    LAST_ID.fetch_add(1, Ordering::SeqCst)
}

/// A plain reply (to a message id), the same shape grammers' `InputMessage`
/// replies serialize to.
pub(crate) fn input_reply_to(reply_to_msg_id: i32) -> tl::enums::InputReplyTo {
    tl::enums::InputReplyTo::Message(tl::types::InputReplyToMessage {
        reply_to_msg_id,
        top_msg_id: None,
        reply_to_peer_id: None,
        quote_text: None,
        quote_entities: None,
        quote_offset: None,
        monoforum_peer_id: None,
        todo_item_id: None,
        poll_option: None,
    })
}

/// Private-chat sends — text and media alike — reply with
/// `updateShortSentMessage`, which carries no peer list. Bots edit and reply
/// through the returned message's chat, so fill it from the full-peer cache
/// (the user a private reply goes to has typically just been seen in the very
/// update that triggered it; resolutions feed the cache too). Only a
/// never-seen peer pays one resolve; group sends echo the full `Updates`
/// with users/chats and are unaffected.
pub(crate) async fn patch_short_sent_chat(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_id: i64,
    message_value: &mut Value,
) {
    if !message_value["chat"].is_null() {
        return;
    }
    // Read and drop the lock before any await: the resolve below may take
    // arbitrarily long.
    let cached_full = peers_full.lock().unwrap().get(&chat_id).cloned();
    let chat = match cached_full {
        Some(peer) => peer_json(&peer),
        None => match resolve_peer_obj(client, session, peers_full, chat_id).await {
            // The resolve's ingest already cached the full peer; nothing
            // more to keep.
            Ok(peer) => peer_json(&peer),
            Err(_) => chat_json_stub(chat_id, "private"),
        },
    };
    message_value["chat"] = chat;
}

/// The entity list the Python layer produced (its parse-mode parser, or the
/// caller's `entities=`), as raw TL entities. The core never parses text
/// itself: no list means plain text.
pub(crate) fn entities_from_json(
    entities_json: Option<&str>,
) -> PyResult<Vec<tl::enums::MessageEntity>> {
    let Some(text) = entities_json else {
        return Ok(Vec::new());
    };
    let list: Vec<Value> =
        serde_json::from_str(text).map_err(|e| config_err(format!("invalid entities: {e}")))?;

    let mut entities = Vec::with_capacity(list.len());
    for entity in list {
        let ty = entity
            .get("type")
            .and_then(Value::as_str)
            .ok_or_else(|| config_err("every entity needs a type"))?;
        let offset = entity.get("offset").and_then(Value::as_i64).unwrap_or(0) as i32;
        let length = entity.get("length").and_then(Value::as_i64).unwrap_or(0) as i32;
        let field = |name: &str| {
            entity
                .get(name)
                .and_then(Value::as_str)
                .map(|value| value.to_string())
        };
        let entity = match ty {
            "mention" => tl::enums::MessageEntity::Mention(tl::types::MessageEntityMention {
                offset,
                length,
            }),
            "hashtag" => tl::enums::MessageEntity::Hashtag(tl::types::MessageEntityHashtag {
                offset,
                length,
            }),
            "cashtag" => tl::enums::MessageEntity::Cashtag(tl::types::MessageEntityCashtag {
                offset,
                length,
            }),
            "bot_command" => {
                tl::enums::MessageEntity::BotCommand(tl::types::MessageEntityBotCommand {
                    offset,
                    length,
                })
            }
            "url" => tl::enums::MessageEntity::Url(tl::types::MessageEntityUrl { offset, length }),
            "email" => {
                tl::enums::MessageEntity::Email(tl::types::MessageEntityEmail { offset, length })
            }
            "phone_number" => {
                tl::enums::MessageEntity::Phone(tl::types::MessageEntityPhone { offset, length })
            }
            "bank_card" => tl::enums::MessageEntity::BankCard(tl::types::MessageEntityBankCard {
                offset,
                length,
            }),
            "bold" => {
                tl::enums::MessageEntity::Bold(tl::types::MessageEntityBold { offset, length })
            }
            "italic" => {
                tl::enums::MessageEntity::Italic(tl::types::MessageEntityItalic { offset, length })
            }
            "underline" => tl::enums::MessageEntity::Underline(tl::types::MessageEntityUnderline {
                offset,
                length,
            }),
            "strikethrough" => {
                tl::enums::MessageEntity::Strike(tl::types::MessageEntityStrike { offset, length })
            }
            "spoiler" => tl::enums::MessageEntity::Spoiler(tl::types::MessageEntitySpoiler {
                offset,
                length,
            }),
            "code" => {
                tl::enums::MessageEntity::Code(tl::types::MessageEntityCode { offset, length })
            }
            "pre" => tl::enums::MessageEntity::Pre(tl::types::MessageEntityPre {
                offset,
                length,
                language: field("language").unwrap_or_default(),
            }),
            "blockquote" => {
                tl::enums::MessageEntity::Blockquote(tl::types::MessageEntityBlockquote {
                    offset,
                    length,
                    collapsed: false,
                })
            }
            "text_link" => tl::enums::MessageEntity::TextUrl(tl::types::MessageEntityTextUrl {
                offset,
                length,
                url: field("url").unwrap_or_default(),
            }),
            "text_mention" => {
                tl::enums::MessageEntity::MentionName(tl::types::MessageEntityMentionName {
                    offset,
                    length,
                    user_id: entity
                        .get("user_id")
                        .and_then(Value::as_i64)
                        .unwrap_or_default(),
                })
            }
            "custom_emoji" => {
                tl::enums::MessageEntity::CustomEmoji(tl::types::MessageEntityCustomEmoji {
                    offset,
                    length,
                    document_id: entity
                        .get("custom_emoji_id")
                        .and_then(Value::as_i64)
                        .unwrap_or_default(),
                })
            }
            _ => return Err(config_err(format!("unsupported entity type {ty:?}"))),
        };
        entities.push(entity);
    }
    Ok(entities)
}

/// Fix up mention-name entities the same way grammers' high-level
/// send/edit does (`parse_mention_entities`): the parsers can only emit a
/// bare user id, but the wire wants the session's access hash bound to it.
/// `None` means "no entities at all" — the wire's way of saying plain text.
pub(crate) async fn resolve_mention_entities(
    session: &SqliteSession,
    entities: Vec<tl::enums::MessageEntity>,
) -> Option<Vec<tl::enums::MessageEntity>> {
    if entities.is_empty() {
        return None;
    }

    if entities
        .iter()
        .any(|e| matches!(e, tl::enums::MessageEntity::MentionName(_)))
    {
        let mut entities = entities;
        for entity in entities.iter_mut() {
            if let tl::enums::MessageEntity::MentionName(mention) = entity {
                *entity = tl::enums::MessageEntity::InputMessageEntityMentionName(
                    tl::types::InputMessageEntityMentionName {
                        offset: mention.offset,
                        length: mention.length,
                        user_id: tl::enums::InputUser::User(tl::types::InputUser {
                            user_id: mention.user_id,
                            access_hash: session
                                .peer(PeerId::user_unchecked(mention.user_id))
                                .await
                                .ok()
                                .flatten()
                                .and_then(|peer| peer.auth())
                                .unwrap_or_default()
                                .hash(),
                        }),
                    },
                );
            }
        }
        return Some(entities);
    }

    Some(entities)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::entities_value;

    /// Every entity type a received message carries can be sent back as-is
    /// (`send_message(m.text, entities=m.entities)`).
    #[test]
    fn received_entity_types_can_be_sent_back() {
        let kinds = [
            "mention",
            "hashtag",
            "cashtag",
            "bot_command",
            "url",
            "email",
            "phone_number",
            "bank_card",
            "bold",
            "italic",
            "underline",
            "strikethrough",
            "spoiler",
            "code",
            "pre",
            "text_link",
            "text_mention",
            "blockquote",
            "custom_emoji",
        ];
        let list: Vec<Value> = kinds
            .iter()
            .enumerate()
            .map(|(i, kind)| serde_json::json!({"type": kind, "offset": i, "length": 1}))
            .collect();
        let entities = entities_from_json(Some(&Value::Array(list).to_string())).unwrap();
        let back = entities_value(Some(&entities));
        let types: Vec<&str> = back
            .as_array()
            .unwrap()
            .iter()
            .map(|entity| entity["type"].as_str().unwrap())
            .collect();
        assert_eq!(types, kinds);
    }
}
