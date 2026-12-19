//! Helpers shared by the send and edit methods: random ids, reply
//! references, entities, and the short-sent chat patch.

use std::sync::atomic::{AtomicI64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use grammers_session::storages::SqliteSession;
use grammers_session::types::PeerId;
use grammers_session::Session as _;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::Value;

use crate::client::bridge::{config_err, err_payload};
use crate::client::context::Ctx;
use crate::convert::{chat_json_stub, peer_json};

/// The delivery flags every `messages.send*` takes.
#[derive(Clone, Copy)]
pub(crate) struct SendOptions {
    /// Deliver without a notification (`disable_notification`).
    pub silent: bool,
    /// Schedule the message for this unix time instead of sending it now.
    pub schedule_date: Option<i32>,
    /// Forbid forwarding and saving (`protect_content`).
    pub noforwards: bool,
    /// The message this one replies to, if any.
    pub reply_to_message_id: Option<i32>,
}

/// The text a media send carries: the caption and the entity list the
/// Python layer parsed for it.
#[derive(Default)]
pub(crate) struct Caption {
    pub text: String,
    pub entities: Vec<tl::enums::MessageEntity>,
}

/// A unique id for a send, as grammers makes them: a nanosecond timestamp
/// seeds an atomic counter that then increments.
pub(crate) fn generate_random_id() -> i64 {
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

/// The search filter a Pyrogram `MessagesFilter` value names.
pub(crate) fn messages_filter(name: &str) -> Result<tl::enums::MessagesFilter, Value> {
    use tl::enums::MessagesFilter as F;
    Ok(match name {
        "empty" => F::InputMessagesFilterEmpty,
        "photo" => F::InputMessagesFilterPhotos,
        "video" => F::InputMessagesFilterVideo,
        "photo_video" => F::InputMessagesFilterPhotoVideo,
        "document" => F::InputMessagesFilterDocument,
        "url" => F::InputMessagesFilterUrl,
        "animation" => F::InputMessagesFilterGif,
        "voice_note" => F::InputMessagesFilterVoice,
        "video_note" => F::InputMessagesFilterRoundVideo,
        "audio" => F::InputMessagesFilterMusic,
        "chat_photo" => F::InputMessagesFilterChatPhotos,
        "phone_call" => {
            F::InputMessagesFilterPhoneCalls(tl::types::InputMessagesFilterPhoneCalls {
                missed: false,
            })
        }
        "mention" => F::InputMessagesFilterMyMentions,
        "location" => F::InputMessagesFilterGeo,
        "contact" => F::InputMessagesFilterContacts,
        "pinned" => F::InputMessagesFilterPinned,
        other => {
            return Err(err_payload(
                "config",
                format!("unknown messages filter {other:?}"),
            ))
        }
    })
}

/// A plain reply to a message id.
pub(crate) fn input_reply_to(reply_to_msg_id: i32) -> tl::enums::InputReplyTo {
    tl::enums::InputReplyTo::Message(tl::types::InputReplyToMessage {
        reply_to_msg_id,
        top_msg_id: None,
        reply_to_peer_id: None,
        quote_text: None,
        quote_rich: None,
        quote_entities: None,
        quote_offset: None,
        monoforum_peer_id: None,
        todo_item_id: None,
        poll_option: None,
    })
}

/// Private-chat sends reply with `updateShortSentMessage`, which carries no
/// peers, so the echoed message has no chat. Fill it from the full-peer
/// cache, resolving the peer only if it was never seen.
pub(crate) async fn patch_short_sent_chat(ctx: &Ctx, chat_id: i64, message_value: &mut Value) {
    if !message_value["chat"].is_null() {
        return;
    }
    let chat = match ctx.cached_peer(chat_id) {
        Some(peer) => peer_json(&peer),
        None => match ctx.resolve_peer_obj(chat_id).await {
            Ok(peer) => peer_json(&peer),
            Err(_) => chat_json_stub(chat_id, "private"),
        },
    };
    message_value["chat"] = chat;
}

/// The entity list the Python layer produced (parsed text or the caller's
/// `entities=`) as TL entities; no list means plain text.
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

/// Bind the session's access hash to mention-name entities, which the
/// parser emits with a bare user id. Returns `None` for no entities.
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

    #[test]
    fn every_pyrogram_messages_filter_has_a_wire_filter() {
        for name in [
            "empty",
            "photo",
            "video",
            "photo_video",
            "document",
            "url",
            "animation",
            "voice_note",
            "video_note",
            "audio",
            "chat_photo",
            "phone_call",
            "mention",
            "location",
            "contact",
            "pinned",
        ] {
            assert!(messages_filter(name).is_ok(), "{name}");
        }
        assert!(matches!(
            messages_filter("animation"),
            Ok(tl::enums::MessagesFilter::InputMessagesFilterGif)
        ));
        assert!(messages_filter("polls").is_err());
    }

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
