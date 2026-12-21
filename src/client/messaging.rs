//! Helpers shared by the send and edit methods: random ids, reply
//! references, entities, and the short-sent chat patch.

use std::sync::atomic::{AtomicI64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::session::PyrogramSession;
use grammers_session::Session as _;
use grammers_session::types::PeerId;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde::Deserialize;
use serde_json::Value;

use crate::client::bridge::{Arg, CoreResult, config_err, err_payload, flag, to_py_err};
use crate::client::context::Ctx;
use crate::client::rich_messages::{RichTextArg, quote_rich_texts};
use crate::convert::{chat_json_stub, edited_message_json, peer_json};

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
    /// The business connection to send through, on behalf of the business
    /// account (`invokeWithBusinessConnection`).
    pub business: Option<String>,
    /// Pay to send past the broadcast limit (`allow_paid_broadcast`).
    pub paid_floodskip: bool,
    /// The Telegram Stars paid to message a chat that charges for messages
    /// (`paid_message_star_count`).
    pub paid_stars: Option<i64>,
    /// The topic of a channel's direct messages chat to send to: the id of
    /// the user it is with (`direct_messages_topic_id`).
    pub direct_topic: Option<i64>,
    /// The post to suggest to a channel (`suggested_post_parameters`).
    pub suggested_post: Option<tl::enums::SuggestedPost>,
    /// Send an ephemeral message instead, one only its receiver sees
    /// (`ephemeral_message_parameters`).
    pub ephemeral: Option<EphemeralArg>,
}

/// An ephemeral send's parameters as the Python layer passes them
/// (`EphemeralMessageParameters`): the user who sees the message, and the
/// callback query it answers, whose message it may replace.
#[derive(Deserialize, Default, Clone)]
#[serde(default)]
pub(crate) struct EphemeralArg {
    pub receiver_user_id: Option<i64>,
    pub callback_query_id: Option<i64>,
    pub replace_callback_query_message: bool,
}

/// A send's options as the Python layer passes them (`send_options`),
/// every field optional; `None` is a plain send.
#[derive(Deserialize, Default)]
#[serde(default)]
pub(crate) struct SendOptionsArg {
    disable_notification: bool,
    schedule_date: Option<i32>,
    protect_content: bool,
    reply_to: Option<ReplyToArg>,
    effect_id: Option<i64>,
    invert_media: bool,
    business_connection_id: Option<String>,
    allow_paid_broadcast: bool,
    paid_message_star_count: Option<i64>,
    direct_messages_topic_id: Option<i64>,
    suggested_post: Option<SuggestedPostArg>,
    ephemeral: Option<EphemeralArg>,
}

/// A suggested post's terms as the Python layer passes them
/// (`SuggestedPostParameters`): the price, and when to publish it.
#[derive(Deserialize, Default)]
#[serde(default)]
pub(crate) struct SuggestedPostArg {
    price: Option<SuggestedPostPriceArg>,
    send_date: Option<i32>,
}

/// A `SuggestedPostPrice`: Telegram Stars (`XTR`) or nanograms of TON.
#[derive(Deserialize)]
pub(crate) struct SuggestedPostPriceArg {
    currency: String,
    amount: i64,
}

impl SuggestedPostArg {
    /// The wire `suggestedPost`; a currency other than Stars and TON is
    /// refused.
    fn into_tl(self) -> PyResult<tl::enums::SuggestedPost> {
        let price = match self.price {
            None => None,
            Some(price) => Some(match price.currency.as_str() {
                "XTR" => tl::enums::StarsAmount::Amount(tl::types::StarsAmount {
                    amount: price.amount,
                    nanos: 0,
                }),
                "TON" => tl::enums::StarsAmount::StarsTonAmount(tl::types::StarsTonAmount {
                    amount: price.amount,
                }),
                other => {
                    return Err(config_err(format!(
                        "a suggested post's price is in \"XTR\" or \"TON\", not {other:?}"
                    )));
                }
            }),
        };
        Ok(tl::enums::SuggestedPost::Post(tl::types::SuggestedPost {
            accepted: false,
            rejected: false,
            price,
            schedule_date: self.send_date,
        }))
    }
}

impl SendOptions {
    /// The options of a send from its `send_options` argument.
    pub(crate) fn new(options: Option<Arg<SendOptionsArg>>) -> PyResult<Self> {
        let options = options.map(|Arg(options)| options).unwrap_or_default();
        Ok(Self {
            silent: options.disable_notification,
            schedule_date: options.schedule_date,
            noforwards: options.protect_content,
            reply_to: options.reply_to.map(ReplyTo::new).transpose()?.flatten(),
            effect: options.effect_id,
            invert_media: options.invert_media,
            business: options.business_connection_id,
            paid_floodskip: options.allow_paid_broadcast,
            paid_stars: options.paid_message_star_count,
            direct_topic: options.direct_messages_topic_id,
            suggested_post: options
                .suggested_post
                .map(SuggestedPostArg::into_tl)
                .transpose()?,
            ephemeral: options.ephemeral,
        })
    }

    /// The wire reply target, resolving the chats it names. In a direct
    /// messages chat it names the topic too, replying or not.
    pub(crate) async fn input_reply_to(
        &self,
        ctx: &Ctx,
    ) -> CoreResult<Option<tl::enums::InputReplyTo>> {
        let topic: Option<tl::enums::InputPeer> = match self.direct_topic {
            Some(user_id) => Some(ctx.peer_ref(user_id).await?.into()),
            None => None,
        };
        match (&self.reply_to, topic) {
            (Some(reply_to), topic) => reply_to.input(ctx, topic).await,
            (None, Some(monoforum_peer_id)) => Ok(Some(tl::enums::InputReplyTo::MonoForum(
                tl::types::InputReplyToMonoForum { monoforum_peer_id },
            ))),
            (None, None) => Ok(None),
        }
    }

    /// The business connection the send goes through, if any.
    pub(crate) fn business(&self) -> Option<&str> {
        self.business.as_deref()
    }

    /// The id of the message this one replies to (or of its topic).
    pub(crate) fn reply_to_message_id(&self) -> Option<i32> {
        self.reply_to.as_ref().and_then(ReplyTo::message_id)
    }
}

/// Tag a message sent or edited through a business connection with it, as
/// the business updates tag the account's messages.
pub(crate) fn tag_business(message: &mut Value, business: Option<&str>) {
    if let (Some(connection_id), Some(fields)) = (business, message.as_object_mut()) {
        fields.insert("business_connection_id".into(), connection_id.into());
    }
}

/// A point on the map, `accuracy` its radius of uncertainty in meters.
pub(crate) fn input_geo_point(
    latitude: f64,
    longitude: f64,
    accuracy: Option<f64>,
) -> tl::enums::InputGeoPoint {
    tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
        lat: latitude,
        long: longitude,
        accuracy_radius: accuracy.map(|meters| meters.round() as i32),
    })
}

/// How a live location moves (past Pyrogram 2.0.106): for how long it can
/// be updated, which way it heads, and how close another user gets before
/// an alert.
#[derive(Default)]
pub(crate) struct LiveLocation {
    pub period: Option<i32>,
    pub heading: Option<i32>,
    pub proximity_alert_radius: Option<i32>,
}

impl LiveLocation {
    /// The live location media at `geo_point`.
    pub(crate) fn media(self, geo_point: tl::enums::InputGeoPoint) -> tl::enums::InputMedia {
        tl::enums::InputMedia::GeoLive(tl::types::InputMediaGeoLive {
            stopped: false,
            geo_point,
            heading: self.heading,
            period: self.period,
            proximity_notification_radius: self.proximity_alert_radius,
        })
    }
}

/// Edit a live location message's media (a move, or a stop) and return
/// the edited message, tagged with the business connection it went through.
pub(crate) async fn edit_live_location(
    ctx: &Ctx,
    chat_id: i64,
    message_id: i32,
    media: tl::enums::InputMedia,
    reply_markup: Option<tl::enums::ReplyMarkup>,
    business: Option<&str>,
) -> CoreResult<Value> {
    let peer_ref = ctx.peer_ref(chat_id).await?;
    let request = tl::functions::messages::EditMessage {
        no_webpage: false,
        invert_media: false,
        peer: peer_ref.into(),
        id: message_id,
        message: None,
        media: Some(media),
        reply_markup,
        entities: None,
        schedule_date: None,
        schedule_repeat_period: None,
        quick_reply_shortcut_id: None,
        rich_message: None,
    };
    let updates = ctx.invoke_as(business, request).await?;
    ctx.ingest_updates(&updates).await;
    let mut edited = edited_message_json(&updates, chat_id, message_id, "");
    tag_business(&mut edited, business);
    Ok(edited)
}

/// The id of a forum's General topic: posting there takes no reply.
const GENERAL_TOPIC_ID: i32 = 1;

/// A send's reply target as the Python layer describes it (`reply_to` in
/// `send_options`): the message replied to, possibly in another chat and
/// with a quote of it, and the forum topic (message thread) to post in.
#[derive(Deserialize, Default)]
#[serde(default)]
pub(crate) struct ReplyToArg {
    message_id: Option<i32>,
    message_thread_id: Option<i32>,
    chat_id: Option<i64>,
    quote: Option<String>,
    quote_entities: Option<Vec<Entity>>,
    quote_position: Option<i32>,
    ephemeral_message_id: Option<i32>,
    /// A quote of a rich message, as its rich texts (past Pyrogram 2.0.106).
    quote_rich_texts: Option<Vec<RichTextArg>>,
}

/// A resolved [`ReplyToArg`]: its quote entities in TL form.
pub(crate) struct ReplyTo {
    message_id: Option<i32>,
    /// An ephemeral message replied to, by its ephemeral id.
    ephemeral_message_id: Option<i32>,
    thread_id: Option<i32>,
    chat_id: Option<i64>,
    quote: Option<String>,
    quote_entities: Vec<tl::enums::MessageEntity>,
    quote_position: Option<i32>,
    quote_rich: Option<Vec<tl::enums::RichText>>,
}

impl ReplyTo {
    /// The reply target, or `None` when there is nothing to reply to
    /// (a plain send).
    fn new(arg: ReplyToArg) -> PyResult<Option<Self>> {
        let reply = Self {
            message_id: arg.message_id,
            thread_id: arg.message_thread_id,
            chat_id: arg.chat_id,
            quote: arg.quote,
            quote_entities: tl_entities(arg.quote_entities.map(Arg))?,
            quote_position: arg.quote_position,
            ephemeral_message_id: arg.ephemeral_message_id,
            quote_rich: arg
                .quote_rich_texts
                .map(|texts| quote_rich_texts(&texts))
                .transpose()
                .map_err(to_py_err)?,
        };
        let replies = reply.message_id().is_some() || reply.ephemeral_message_id.is_some();
        Ok(replies.then_some(reply))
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

    /// The wire form, resolving the other chat and quote mentions;
    /// `topic` is the direct messages topic the reply goes to.
    pub(crate) async fn input(
        &self,
        ctx: &Ctx,
        topic: Option<tl::enums::InputPeer>,
    ) -> CoreResult<Option<tl::enums::InputReplyTo>> {
        if let Some(id) = self.ephemeral_message_id {
            return Ok(Some(tl::enums::InputReplyTo::EphemeralMessage(
                tl::types::InputReplyToEphemeralMessage { id },
            )));
        }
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
                quote_rich: self.quote_rich.clone(),
                quote_entities: resolve_mention_entities(&ctx.session, self.quote_entities.clone())
                    .await,
                quote_offset: self.quote_position,
                monoforum_peer_id: topic,
                todo_item_id: None,
                poll_option: None,
            },
        )))
    }
}

/// The link preview a text send or edit asks for: the page and the size
/// of its media.
#[derive(Deserialize)]
pub(crate) struct WebPageArg {
    url: String,
    #[serde(default, deserialize_with = "flag")]
    prefer_large_media: bool,
    #[serde(default, deserialize_with = "flag")]
    prefer_small_media: bool,
}

/// The web page media that makes Telegram build the preview `web_page`
/// asks for. `None` leaves the preview to Telegram.
pub(crate) fn web_page_media(web_page: Option<Arg<WebPageArg>>) -> Option<tl::enums::InputMedia> {
    web_page.map(|Arg(page)| {
        tl::enums::InputMedia::WebPage(tl::types::InputMediaWebPage {
            force_large_media: page.prefer_large_media,
            force_small_media: page.prefer_small_media,
            // send the text even if no preview can be built
            optional: true,
            url: page.url,
        })
    })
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
            ));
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

/// One message entity as the Python layer describes it: Pyrogram's
/// `MessageEntity`, its `type` as the enum value.
#[derive(Deserialize)]
pub(crate) struct Entity {
    #[serde(default)]
    offset: i32,
    #[serde(default)]
    length: i32,
    #[serde(flatten)]
    kind: EntityKind,
}

/// An entity's `type` and the fields that type carries.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum EntityKind {
    Mention,
    Hashtag,
    Cashtag,
    BotCommand,
    Url,
    Email,
    PhoneNumber,
    BankCard,
    TonAddress,
    Bold,
    Italic,
    Underline,
    Strikethrough,
    Spoiler,
    Code,
    Pre {
        #[serde(default)]
        language: Option<String>,
    },
    Blockquote,
    ExpandableBlockquote,
    DateTime {
        unix_time: i32,
        #[serde(default)]
        date_time_format: Option<String>,
    },
    TextLink {
        #[serde(default)]
        url: Option<String>,
    },
    TextMention {
        #[serde(default)]
        user_id: Option<i64>,
    },
    CustomEmoji {
        #[serde(default)]
        custom_emoji_id: Option<i64>,
    },
}

impl Entity {
    /// The TL entity; a `date_time` entity's format is checked here.
    pub(crate) fn into_tl(self) -> PyResult<tl::enums::MessageEntity> {
        use tl::enums::MessageEntity as E;
        use tl::types as t;
        let Self {
            offset,
            length,
            kind,
        } = self;
        Ok(match kind {
            EntityKind::Mention => E::Mention(t::MessageEntityMention { offset, length }),
            EntityKind::Hashtag => E::Hashtag(t::MessageEntityHashtag { offset, length }),
            EntityKind::Cashtag => E::Cashtag(t::MessageEntityCashtag { offset, length }),
            EntityKind::BotCommand => E::BotCommand(t::MessageEntityBotCommand { offset, length }),
            EntityKind::Url => E::Url(t::MessageEntityUrl { offset, length }),
            EntityKind::Email => E::Email(t::MessageEntityEmail { offset, length }),
            EntityKind::PhoneNumber => E::Phone(t::MessageEntityPhone { offset, length }),
            EntityKind::BankCard => E::BankCard(t::MessageEntityBankCard { offset, length }),
            EntityKind::TonAddress => E::TonAddress(t::MessageEntityTonAddress { offset, length }),
            EntityKind::Bold => E::Bold(t::MessageEntityBold { offset, length }),
            EntityKind::Italic => E::Italic(t::MessageEntityItalic { offset, length }),
            EntityKind::Underline => E::Underline(t::MessageEntityUnderline { offset, length }),
            EntityKind::Strikethrough => E::Strike(t::MessageEntityStrike { offset, length }),
            EntityKind::Spoiler => E::Spoiler(t::MessageEntitySpoiler { offset, length }),
            EntityKind::Code => E::Code(t::MessageEntityCode { offset, length }),
            EntityKind::Pre { language } => E::Pre(t::MessageEntityPre {
                offset,
                length,
                language: language.unwrap_or_default(),
            }),
            EntityKind::Blockquote | EntityKind::ExpandableBlockquote => {
                E::Blockquote(t::MessageEntityBlockquote {
                    offset,
                    length,
                    collapsed: matches!(kind, EntityKind::ExpandableBlockquote),
                })
            }
            EntityKind::DateTime {
                unix_time,
                date_time_format,
            } => {
                let format = date_time_format.unwrap_or_default();
                if !is_date_time_format(&format) {
                    return Err(config_err(format!("invalid date_time_format {format:?}")));
                }
                E::FormattedDate(t::MessageEntityFormattedDate {
                    relative: format == "r",
                    short_time: format.contains('t'),
                    long_time: format.contains('T'),
                    short_date: format.contains('d'),
                    long_date: format.contains('D'),
                    day_of_week: format.contains('w'),
                    offset,
                    length,
                    date: unix_time,
                })
            }
            EntityKind::TextLink { url } => E::TextUrl(t::MessageEntityTextUrl {
                offset,
                length,
                url: url.unwrap_or_default(),
            }),
            EntityKind::TextMention { user_id } => E::MentionName(t::MessageEntityMentionName {
                offset,
                length,
                user_id: user_id.unwrap_or_default(),
            }),
            EntityKind::CustomEmoji { custom_emoji_id } => {
                E::CustomEmoji(t::MessageEntityCustomEmoji {
                    offset,
                    length,
                    document_id: custom_emoji_id.unwrap_or_default(),
                })
            }
        })
    }
}

/// The entity list the Python layer produced (parsed text or the caller's
/// `entities=`) as TL entities; no list means plain text.
pub(crate) fn tl_entities(
    entities: Option<Arg<Vec<Entity>>>,
) -> PyResult<Vec<tl::enums::MessageEntity>> {
    entities
        .map(|Arg(entities)| entities)
        .unwrap_or_default()
        .into_iter()
        .map(Entity::into_tl)
        .collect()
}

/// Whether `format` is a Bot API `date_time_format`: `r`, or an optional
/// `w`, then `d` or `D`, then `t` or `T`.
pub(crate) fn is_date_time_format(format: &str) -> bool {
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

/// [`resolve_mention_entities`] as a list, empty for no entities.
pub(crate) async fn resolve_mentions(
    session: &PyrogramSession,
    entities: Vec<tl::enums::MessageEntity>,
) -> Vec<tl::enums::MessageEntity> {
    resolve_mention_entities(session, entities)
        .await
        .unwrap_or_default()
}

/// [`resolve_mention_entities`] for a text that carries its own entities
/// (poll questions and options, checklist titles and tasks).
pub(crate) async fn resolve_text_mentions(
    session: &PyrogramSession,
    text: &mut tl::enums::TextWithEntities,
) {
    let tl::enums::TextWithEntities::Entities(text) = text;
    let entities = std::mem::take(&mut text.entities);
    text.entities = resolve_mentions(session, entities).await;
}

/// Bind the session's access hash to mention-name entities, which the
/// parser emits with a bare user id. Returns `None` for no entities.
pub(crate) async fn resolve_mention_entities(
    session: &PyrogramSession,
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

    fn entities_from_value(value: &Value) -> PyResult<Vec<tl::enums::MessageEntity>> {
        let entities = Vec::<Entity>::deserialize(value)
            .map_err(|e| config_err(format!("invalid entities: {e}")))?;
        tl_entities(Some(Arg(entities)))
    }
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
            "ton_address",
        ];
        let list: Vec<Value> = kinds
            .iter()
            .enumerate()
            .map(|(i, kind)| serde_json::json!({"type": kind, "offset": i, "length": 1}))
            .collect();
        let entities = entities_from_value(&Value::Array(list)).unwrap();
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

        let arg = serde_json::from_value(serde_json::json!({
            "disable_notification": true, "schedule_date": 9, "protect_content": true,
            "reply_to": {"message_id": 3}, "effect_id": 5_104_841_245_755_180_586_i64,
        }))
        .unwrap();
        let options = SendOptions::new(Some(Arg(arg))).unwrap();
        assert!(options.silent && options.noforwards);
        assert_eq!(options.schedule_date, Some(9));
        assert_eq!(options.reply_to_message_id(), Some(3));
        assert_eq!(options.effect, Some(5_104_841_245_755_180_586));
        assert!(options.business().is_none());
        assert!(!options.paid_floodskip && options.paid_stars.is_none());
        let paid = serde_json::json!({"allow_paid_broadcast": true, "paid_message_star_count": 25});
        let paid = SendOptions::new(Some(Arg(serde_json::from_value(paid).unwrap()))).unwrap();
        assert!(paid.paid_floodskip);
        assert_eq!(paid.paid_stars, Some(25));
        assert!(paid.direct_topic.is_none() && paid.suggested_post.is_none());
        let arg = serde_json::from_value(serde_json::json!({"business_connection_id": "bc"}));
        let options = SendOptions::new(Some(Arg(arg.unwrap()))).unwrap();
        assert_eq!(options.business(), Some("bc"));
        let mut message = serde_json::json!({"id": 1});
        tag_business(&mut message, options.business());
        assert_eq!(message["business_connection_id"], "bc");
        let mut plain = serde_json::json!({"id": 1});
        tag_business(&mut plain, None);
        assert!(plain.get("business_connection_id").is_none());
        let soon = serde_json::json!({"schedule_date": "soon"});
        assert!(serde_json::from_value::<SendOptionsArg>(soon).is_err());
    }

    fn suggested(value: serde_json::Value) -> PyResult<tl::enums::SuggestedPost> {
        serde_json::from_value::<SuggestedPostArg>(value)
            .unwrap()
            .into_tl()
    }

    /// Suggested posts are priced in Stars or TON, and may name a date.
    #[test]
    fn suggested_posts_carry_their_price_and_date() {
        let stars = suggested(serde_json::json!({
            "price": {"currency": "XTR", "amount": 50}, "send_date": 1_800_000_000,
        }))
        .unwrap();
        let tl::enums::SuggestedPost::Post(post) = stars;
        assert!(!post.accepted && !post.rejected);
        assert_eq!(post.schedule_date, Some(1_800_000_000));
        assert!(matches!(
            post.price,
            Some(tl::enums::StarsAmount::Amount(tl::types::StarsAmount {
                amount: 50,
                nanos: 0
            }))
        ));
        let tl::enums::SuggestedPost::Post(ton) =
            suggested(serde_json::json!({"price": {"currency": "TON", "amount": 10}})).unwrap();
        assert!(matches!(
            ton.price,
            Some(tl::enums::StarsAmount::StarsTonAmount(
                tl::types::StarsTonAmount { amount: 10 }
            ))
        ));
        let tl::enums::SuggestedPost::Post(free) = suggested(serde_json::json!({})).unwrap();
        assert!(free.price.is_none() && free.schedule_date.is_none());
        assert!(suggested(serde_json::json!({"price": {"currency": "USD", "amount": 1}})).is_err());

        let arg = serde_json::json!({"direct_messages_topic_id": 42, "suggested_post": {}});
        let options = SendOptions::new(Some(Arg(serde_json::from_value(arg).unwrap()))).unwrap();
        assert_eq!(options.direct_topic, Some(42));
        assert!(options.suggested_post.is_some());
    }

    /// A point's accuracy is whole meters; a live location carries how it
    /// moves.
    #[test]
    fn live_locations_carry_how_they_move() {
        let tl::enums::InputGeoPoint::Point(point) = input_geo_point(1.5, 2.5, Some(12.6)) else {
            panic!("not a point");
        };
        assert_eq!(
            (point.lat, point.long, point.accuracy_radius),
            (1.5, 2.5, Some(13))
        );
        let live = LiveLocation {
            period: Some(900),
            heading: Some(90),
            proximity_alert_radius: None,
        };
        let tl::enums::InputMedia::GeoLive(live) = live.media(input_geo_point(1.0, 2.0, None))
        else {
            panic!("not a live location");
        };
        assert!(!live.stopped);
        assert_eq!((live.period, live.heading), (Some(900), Some(90)));
        assert!(live.proximity_notification_radius.is_none());
    }

    #[test]
    fn a_picked_link_preview_is_an_optional_web_page() {
        assert!(web_page_media(None).is_none());
        let page = serde_json::from_value(
            serde_json::json!({"url": "https://a.example", "prefer_large_media": true}),
        )
        .unwrap();
        let Some(tl::enums::InputMedia::WebPage(page)) = web_page_media(Some(Arg(page))) else {
            panic!("not a web page");
        };
        assert_eq!(page.url, "https://a.example");
        assert!(page.force_large_media && !page.force_small_media && page.optional);
        assert!(serde_json::from_value::<WebPageArg>(serde_json::json!({})).is_err());
    }

    /// Date entities round-trip through the Bot API's format string.
    #[test]
    fn date_time_entities_round_trip() {
        for format in ["", "r", "w", "wDT", "dt", "D", "T", "wd"] {
            let json = serde_json::json!([{
                "type": "date_time", "offset": 0, "length": 5,
                "unix_time": 1_647_531_900, "date_time_format": format,
            }]);
            let entities = entities_from_value(&json).unwrap();
            let back = entities_value(Some(&entities));
            assert_eq!(back[0]["date_time_format"], format, "{format}");
            assert_eq!(back[0]["unix_time"], 1_647_531_900);
        }
        for bad in ["rw", "Dw", "dD", "tT", "x", "Td"] {
            assert!(!is_date_time_format(bad), "{bad}");
        }
        let missing = serde_json::json!([{"type": "date_time", "offset": 0, "length": 1}]);
        assert!(entities_from_value(&missing).is_err());
        let unknown = serde_json::json!([{"type": "sparkle", "offset": 0, "length": 1}]);
        assert!(entities_from_value(&unknown).is_err());
    }

    fn reply(json: &str) -> Option<ReplyTo> {
        ReplyTo::new(serde_json::from_str(json).unwrap()).expect("valid reply_to")
    }

    /// A topic post replies to the topic's first message; the General
    /// topic (1) and nothing at all take no reply.
    #[test]
    fn reply_to_targets_messages_and_topics() {
        assert!(SendOptions::new(None).unwrap().reply_to.is_none());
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

    #[test]
    fn replies_quote_rich_texts() {
        let arg: SendOptionsArg = serde_json::from_value(serde_json::json!({
            "reply_to": {"message_id": 3, "quote_rich_texts": ["a", {"type": "bold", "text": "b"}]},
        }))
        .unwrap();
        let options = SendOptions::new(Some(Arg(arg))).unwrap();
        let quote = options
            .reply_to
            .as_ref()
            .unwrap()
            .quote_rich
            .as_ref()
            .unwrap();
        assert!(matches!(&quote[0], tl::enums::RichText::TextPlain(t) if t.text == "a"));
        assert!(matches!(&quote[1], tl::enums::RichText::TextBold(_)));
    }

    #[test]
    fn ephemeral_sends_and_replies_to_ephemeral_messages() {
        let arg: SendOptionsArg = serde_json::from_value(serde_json::json!({
            "ephemeral": {"receiver_user_id": 42, "replace_callback_query_message": true},
            "reply_to": {"ephemeral_message_id": 3},
        }))
        .unwrap();
        let options = SendOptions::new(Some(Arg(arg))).unwrap();
        let ephemeral = options.ephemeral.as_ref().unwrap();
        assert_eq!(ephemeral.receiver_user_id, Some(42));
        assert_eq!(ephemeral.callback_query_id, None);
        assert!(ephemeral.replace_callback_query_message);
        let reply = options
            .reply_to
            .as_ref()
            .expect("an ephemeral reply is a reply");
        assert_eq!(reply.ephemeral_message_id, Some(3));
        assert_eq!(reply.message_id(), None);

        let plain = SendOptions::new(None).unwrap();
        assert!(plain.ephemeral.is_none() && plain.reply_to.is_none());
    }
}
