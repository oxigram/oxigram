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

use crate::client::bridge::{config_err, err_payload, CoreResult};
use crate::client::context::Ctx;
use crate::convert::{chat_json_stub, peer_json};

/// The delivery flags every `messages.send*` takes.
pub(crate) struct SendOptions {
    /// Deliver without a notification (`disable_notification`).
    pub silent: bool,
    /// Schedule the message for this unix time instead of sending it now.
    pub schedule_date: Option<i32>,
    /// Forbid forwarding and saving (`protect_content`).
    pub noforwards: bool,
    /// What the message replies to, and the topic it goes to, if any.
    pub reply_to: Option<ReplyTo>,
    /// The message effect to play (private chats only).
    pub effect: Option<i64>,
    /// Show the caption above the media (`show_caption_above_media`).
    pub invert_media: bool,
}

impl SendOptions {
    /// The `options` JSON the Python layer builds for every send:
    /// `disable_notification`, `schedule_date`, `protect_content`,
    /// `reply_to` (see [`ReplyTo`]), `effect_id` and `invert_media`, each
    /// optional. `None` is a plain send.
    pub(crate) fn new(options: Option<&str>) -> PyResult<Self> {
        let value: Value = match options {
            Some(text) => serde_json::from_str(text)
                .map_err(|e| config_err(format!("invalid send options: {e}")))?,
            None => Value::Null,
        };
        let flag = |key: &str| value[key].as_bool().unwrap_or(false);
        let schedule_date = match &value["schedule_date"] {
            Value::Null => None,
            date => Some(
                date.as_i64()
                    .and_then(|date| i32::try_from(date).ok())
                    .ok_or_else(|| config_err(format!("invalid schedule_date: {date}")))?,
            ),
        };
        Ok(Self {
            silent: flag("disable_notification"),
            schedule_date,
            noforwards: flag("protect_content"),
            reply_to: ReplyTo::from_value(&value["reply_to"])?,
            effect: value["effect_id"].as_i64(),
            invert_media: flag("invert_media"),
        })
    }

    /// The wire reply target, resolving the chats it names.
    pub(crate) async fn input_reply_to(
        &self,
        ctx: &Ctx,
    ) -> CoreResult<Option<tl::enums::InputReplyTo>> {
        match &self.reply_to {
            Some(reply_to) => reply_to.input(ctx).await,
            None => Ok(None),
        }
    }

    /// The id of the message this one replies to (or of its topic).
    pub(crate) fn reply_to_message_id(&self) -> Option<i32> {
        self.reply_to.as_ref().and_then(ReplyTo::message_id)
    }
}

/// The id of a forum's General topic: posting there takes no reply.
const GENERAL_TOPIC_ID: i32 = 1;

/// A send's reply target as the Python layer describes it (the `reply_to`
/// JSON): the message replied to, possibly in another chat and with a
/// quote of it, and the forum topic (message thread) to post in.
pub(crate) struct ReplyTo {
    message_id: Option<i32>,
    thread_id: Option<i32>,
    chat_id: Option<i64>,
    quote: Option<String>,
    quote_entities: Vec<tl::enums::MessageEntity>,
    quote_position: Option<i32>,
}

impl ReplyTo {
    /// Parse the `reply_to` object; null (or nothing to reply to) is a
    /// plain send.
    pub(crate) fn from_value(value: &Value) -> PyResult<Option<Self>> {
        if value.is_null() {
            return Ok(None);
        }
        let int = |key: &str| value.get(key).and_then(Value::as_i64);
        let quote_entities = match value.get("quote_entities") {
            Some(list @ Value::Array(_)) => entities_from_json(Some(&list.to_string()))?,
            _ => Vec::new(),
        };
        let reply = Self {
            message_id: int("message_id").map(|id| id as i32),
            thread_id: int("message_thread_id").map(|id| id as i32),
            chat_id: int("chat_id"),
            quote: value
                .get("quote")
                .and_then(Value::as_str)
                .map(str::to_string),
            quote_entities,
            quote_position: int("quote_position").map(|offset| offset as i32),
        };
        Ok((reply.message_id().is_some()).then_some(reply))
    }

    /// The topic, unless it is the General one (which takes no reply).
    fn thread(&self) -> Option<i32> {
        self.thread_id.filter(|&id| id != GENERAL_TOPIC_ID)
    }

    /// The message replied to; a post in a topic that replies to nothing
    /// replies to the topic's first message.
    pub(crate) fn message_id(&self) -> Option<i32> {
        self.message_id.or(self.thread())
    }

    /// The wire form, resolving the other chat and quote mentions.
    pub(crate) async fn input(&self, ctx: &Ctx) -> CoreResult<Option<tl::enums::InputReplyTo>> {
        let Some(reply_to_msg_id) = self.message_id() else {
            return Ok(None);
        };
        let reply_to_peer_id = match self.chat_id {
            Some(chat_id) => Some(ctx.peer_ref(chat_id).await?.into()),
            None => None,
        };
        Ok(Some(tl::enums::InputReplyTo::Message(
            tl::types::InputReplyToMessage {
                reply_to_msg_id,
                top_msg_id: self.thread(),
                reply_to_peer_id,
                quote_text: self.quote.clone(),
                quote_rich: None,
                quote_entities: resolve_mention_entities(&ctx.session, self.quote_entities.clone())
                    .await,
                quote_offset: self.quote_position,
                monoforum_peer_id: None,
                todo_item_id: None,
                poll_option: None,
            },
        )))
    }
}

/// The link preview a text send or edit asks for (the `web_page` JSON:
/// `url`, `prefer_large_media`, `prefer_small_media`), as the web page
/// media that makes Telegram build it. `None` leaves the preview to
/// Telegram.
pub(crate) fn web_page_media(json: Option<&str>) -> PyResult<Option<tl::enums::InputMedia>> {
    let Some(text) = json else {
        return Ok(None);
    };
    let value: Value =
        serde_json::from_str(text).map_err(|e| config_err(format!("invalid web_page: {e}")))?;
    let url = value["url"]
        .as_str()
        .ok_or_else(|| config_err("a link preview needs a url"))?;
    let flag = |key: &str| value[key].as_bool().unwrap_or(false);
    Ok(Some(tl::enums::InputMedia::WebPage(
        tl::types::InputMediaWebPage {
            force_large_media: flag("prefer_large_media"),
            force_small_media: flag("prefer_small_media"),
            // send the text even if no preview can be built
            optional: true,
            url: url.to_string(),
        },
    )))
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
            "blockquote" | "expandable_blockquote" => {
                tl::enums::MessageEntity::Blockquote(tl::types::MessageEntityBlockquote {
                    offset,
                    length,
                    collapsed: ty == "expandable_blockquote",
                })
            }
            "date_time" => {
                let format = field("date_time_format").unwrap_or_default();
                if !is_date_time_format(&format) {
                    return Err(config_err(format!("invalid date_time_format {format:?}")));
                }
                tl::enums::MessageEntity::FormattedDate(tl::types::MessageEntityFormattedDate {
                    relative: format == "r",
                    short_time: format.contains('t'),
                    long_time: format.contains('T'),
                    short_date: format.contains('d'),
                    long_date: format.contains('D'),
                    day_of_week: format.contains('w'),
                    offset,
                    length,
                    date: entity
                        .get("unix_time")
                        .and_then(Value::as_i64)
                        .ok_or_else(|| config_err("a date_time entity needs a unix_time"))?
                        as i32,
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

/// Whether `format` is a Bot API `date_time_format`: `r`, or an optional
/// `w`, then `d` or `D`, then `t` or `T`.
fn is_date_time_format(format: &str) -> bool {
    if format == "r" {
        return true;
    }
    let mut rest = format.strip_prefix('w').unwrap_or(format);
    for pair in [['d', 'D'], ['t', 'T']] {
        if let Some(stripped) = rest.strip_prefix(pair) {
            rest = stripped;
        }
    }
    rest.is_empty()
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
            "expandable_blockquote",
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

    #[test]
    fn send_options_carry_the_flags_the_reply_and_the_effect() {
        let plain = SendOptions::new(None).unwrap();
        assert!(!plain.silent && !plain.noforwards && plain.schedule_date.is_none());
        assert!(plain.reply_to.is_none() && plain.effect.is_none());

        let options = SendOptions::new(Some(
            r#"{"disable_notification": true, "schedule_date": 9, "protect_content": true,
                "reply_to": {"message_id": 3}, "effect_id": 5104841245755180586}"#,
        ))
        .unwrap();
        assert!(options.silent && options.noforwards);
        assert_eq!(options.schedule_date, Some(9));
        assert_eq!(options.reply_to_message_id(), Some(3));
        assert_eq!(options.effect, Some(5_104_841_245_755_180_586));
        assert!(SendOptions::new(Some("{")).is_err());
        assert!(SendOptions::new(Some(r#"{"schedule_date": "soon"}"#)).is_err());
    }

    #[test]
    fn a_picked_link_preview_is_an_optional_web_page() {
        assert!(web_page_media(None).unwrap().is_none());
        let media = web_page_media(Some(
            r#"{"url": "https://a.example", "prefer_large_media": true}"#,
        ))
        .unwrap();
        let Some(tl::enums::InputMedia::WebPage(page)) = media else {
            panic!("not a web page: {media:?}");
        };
        assert_eq!(page.url, "https://a.example");
        assert!(page.force_large_media && !page.force_small_media && page.optional);
        assert!(web_page_media(Some("{}")).is_err());
    }

    /// Date entities round-trip through the Bot API's format string.
    #[test]
    fn date_time_entities_round_trip() {
        for format in ["", "r", "w", "wDT", "dt", "D", "T", "wd"] {
            let json = serde_json::json!([{
                "type": "date_time", "offset": 0, "length": 5,
                "unix_time": 1_647_531_900, "date_time_format": format,
            }]);
            let entities = entities_from_json(Some(&json.to_string())).unwrap();
            let back = entities_value(Some(&entities));
            assert_eq!(back[0]["date_time_format"], format, "{format}");
            assert_eq!(back[0]["unix_time"], 1_647_531_900);
        }
        for bad in ["rw", "Dw", "dD", "tT", "x", "Td"] {
            assert!(!is_date_time_format(bad), "{bad}");
        }
        let missing = r#"[{"type": "date_time", "offset": 0, "length": 1}]"#;
        assert!(entities_from_json(Some(missing)).is_err());
    }

    fn reply(json: &str) -> Option<ReplyTo> {
        let value: Value = serde_json::from_str(json).unwrap();
        ReplyTo::from_value(&value).expect("valid reply_to")
    }

    /// A topic post replies to the topic's first message; the General
    /// topic (1) and nothing at all take no reply.
    #[test]
    fn reply_to_targets_messages_and_topics() {
        assert!(ReplyTo::from_value(&Value::Null).unwrap().is_none());
        assert!(reply(r#"{"message_id": null, "message_thread_id": null}"#).is_none());
        assert!(reply(r#"{"message_id": null, "message_thread_id": 1}"#).is_none());

        let topic = reply(r#"{"message_id": null, "message_thread_id": 10}"#).unwrap();
        assert_eq!((topic.message_id(), topic.thread()), (Some(10), Some(10)));

        let in_topic = reply(r#"{"message_id": 12, "message_thread_id": 10}"#).unwrap();
        assert_eq!(
            (in_topic.message_id(), in_topic.thread()),
            (Some(12), Some(10))
        );

        let general = reply(r#"{"message_id": 12, "message_thread_id": 1}"#).unwrap();
        assert_eq!((general.message_id(), general.thread()), (Some(12), None));

        let quoted = reply(
            r#"{"message_id": 7, "chat_id": -1009, "quote": "part",
                "quote_entities": [{"type": "bold", "offset": 0, "length": 4}],
                "quote_position": 3}"#,
        )
        .unwrap();
        assert_eq!(quoted.chat_id, Some(-1009));
        assert_eq!(quoted.quote.as_deref(), Some("part"));
        assert_eq!(quoted.quote_entities.len(), 1);
        assert_eq!(quoted.quote_position, Some(3));
    }
}
