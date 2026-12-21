//! Inline query results from the descriptors the Python layer writes (see
//! `oxigram/types/inline_results.py`): the result, the web documents it
//! shows and the message picking it sends.

use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde::Deserialize;

use crate::client::bridge::{Arg, CoreResult, flag};
use crate::client::context::Ctx;
use crate::client::markup::{ReplyMarkupArg, tl_reply_markup};
use crate::client::messaging::{Entity, resolve_mention_entities, tl_entities};
use crate::client::payments::InvoiceArg;
use crate::client::rich_messages::{InputRichMessageArg, RichSend};
use crate::client::widgets::WidgetArg;
use crate::file_id::unpack_sendable_file_id;

/// A result descriptor: `{"kind", "id", "type", …, "send_message"}`.
#[derive(Deserialize)]
pub(crate) struct InlineResultArg {
    #[serde(default)]
    id: String,
    #[serde(default, rename = "type")]
    result_type: String,
    #[serde(flatten)]
    kind: ResultKind,
    send_message: InlineMessageArg,
}

/// What a result shows: web documents, or stored media by `file_id`.
#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
enum ResultKind {
    Result {
        #[serde(default)]
        title: Option<String>,
        #[serde(default)]
        description: Option<String>,
        #[serde(default)]
        url: Option<String>,
        #[serde(default)]
        thumb: Option<WebDocumentArg>,
        #[serde(default)]
        content: Option<WebDocumentArg>,
    },
    Photo {
        file_id: String,
    },
    Document {
        file_id: String,
        #[serde(default)]
        title: Option<String>,
        #[serde(default)]
        description: Option<String>,
    },
    /// Past Pyrogram 2.0.106: a game, by its short name
    /// (`InlineQueryResultGame`).
    Game {
        short_name: String,
    },
}

/// A web document Telegram fetches itself, with its size, video or audio
/// attributes.
#[derive(Deserialize)]
struct WebDocumentArg {
    url: String,
    #[serde(default)]
    mime_type: String,
    #[serde(default)]
    attributes: Vec<WebAttributeArg>,
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
enum WebAttributeArg {
    ImageSize {
        #[serde(default)]
        w: i32,
        #[serde(default)]
        h: i32,
    },
    Video {
        #[serde(default)]
        duration: f64,
        #[serde(default)]
        w: i32,
        #[serde(default)]
        h: i32,
    },
    Audio {
        #[serde(default)]
        duration: i32,
        #[serde(default)]
        title: Option<String>,
        #[serde(default)]
        performer: Option<String>,
    },
    /// An attribute the wire has no place for; dropped.
    #[serde(other)]
    Other,
}

/// The message picking a result sends, with its text's entities and its
/// inline keyboard.
#[derive(Deserialize)]
struct InlineMessageArg {
    #[serde(flatten)]
    kind: InlineMessageKind,
    #[serde(default)]
    entities: Option<Vec<Entity>>,
    #[serde(default)]
    reply_markup: Option<ReplyMarkupArg>,
}

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
enum InlineMessageKind {
    Auto {
        #[serde(default)]
        message: String,
    },
    Text {
        #[serde(default)]
        message: String,
        #[serde(default, deserialize_with = "flag")]
        no_webpage: bool,
    },
    Geo {
        #[serde(flatten)]
        point: GeoPointArg,
        #[serde(default)]
        heading: Option<i32>,
        #[serde(default)]
        period: Option<i32>,
        #[serde(default)]
        proximity_notification_radius: Option<i32>,
    },
    Venue {
        #[serde(flatten)]
        point: GeoPointArg,
        #[serde(default)]
        title: String,
        #[serde(default)]
        address: String,
        #[serde(default)]
        provider: String,
        #[serde(default)]
        venue_id: String,
        #[serde(default)]
        venue_type: String,
    },
    /// Past Pyrogram 2.0.106: an invoice (`InputInvoiceMessageContent`).
    Invoice {
        #[serde(flatten)]
        invoice: Box<InvoiceArg>,
    },
    /// Past Pyrogram 2.0.106: a rich message (`InputRichMessageContent`),
    /// without files to upload.
    Rich { rich_message: InputRichMessageArg },
    /// Past Pyrogram 2.0.106: an HTML widget, new or shared
    /// (`InputWidgetMessageContent`, `InputSharedWidgetMessageContent`),
    /// with its caption in `message`.
    Widget {
        #[serde(flatten)]
        widget: WidgetArg,
        #[serde(default)]
        message: String,
        #[serde(default, deserialize_with = "flag")]
        invert_media: bool,
    },
    /// Past Pyrogram 2.0.106: the game of an `InlineQueryResultGame`.
    Game,
    Contact {
        #[serde(default)]
        phone_number: String,
        #[serde(default)]
        first_name: String,
        #[serde(default)]
        last_name: String,
        #[serde(default)]
        vcard: String,
    },
}

#[derive(Deserialize)]
struct GeoPointArg {
    #[serde(default)]
    latitude: f64,
    #[serde(default)]
    longitude: f64,
    /// Past Pyrogram 2.0.106: how far off the point may be, in meters.
    #[serde(default)]
    accuracy_radius: Option<i32>,
}

/// A result with the parts parsed while holding the GIL: its send-message
/// entities and inline keyboard.
pub(crate) struct ResultSpec {
    result: InlineResultArg,
    entities: Vec<tl::enums::MessageEntity>,
    reply_markup: Option<tl::enums::ReplyMarkup>,
    /// The rich message picking the result sends, if it sends one.
    rich: Option<RichSend>,
}

impl ResultSpec {
    pub(crate) fn new(mut result: InlineResultArg) -> PyResult<Self> {
        let entities = tl_entities(result.send_message.entities.take().map(Arg))?;
        let reply_markup = tl_reply_markup(result.send_message.reply_markup.take().map(Arg))?;
        let rich = match &mut result.send_message.kind {
            InlineMessageKind::Rich { .. } => {
                let placeholder = InlineMessageKind::Auto {
                    message: String::new(),
                };
                let InlineMessageKind::Rich { rich_message } =
                    std::mem::replace(&mut result.send_message.kind, placeholder)
                else {
                    unreachable!("matched above")
                };
                Some(RichSend::new(Arg(rich_message), None)?)
            }
            _ => None,
        };
        Ok(Self {
            result,
            entities,
            reply_markup,
            rich,
        })
    }

    /// The wire result, its message's mentions resolved.
    pub(crate) async fn resolve(self, ctx: &Ctx) -> CoreResult<tl::enums::InputBotInlineResult> {
        let message = match self.rich {
            Some(rich) => Some(tl::enums::InputBotInlineMessage::RichMessage(
                tl::types::InputBotInlineMessageRichMessage {
                    reply_markup: self.reply_markup.clone(),
                    rich_message: rich.input(ctx, None, None).await?,
                },
            )),
            None => None,
        };
        let entities = resolve_mention_entities(&ctx.session, self.entities).await;
        self.result.into_tl(entities, self.reply_markup, message)
    }
}

impl GeoPointArg {
    fn into_tl(self) -> tl::enums::InputGeoPoint {
        tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
            lat: self.latitude,
            long: self.longitude,
            accuracy_radius: self.accuracy_radius,
        })
    }
}

impl WebDocumentArg {
    fn into_tl(self) -> tl::enums::InputWebDocument {
        let attributes = self
            .attributes
            .into_iter()
            .filter_map(|attribute| {
                Some(match attribute {
                    WebAttributeArg::ImageSize { w, h } => tl::enums::DocumentAttribute::ImageSize(
                        tl::types::DocumentAttributeImageSize { w, h },
                    ),
                    WebAttributeArg::Video { duration, w, h } => {
                        tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
                            round_message: false,
                            supports_streaming: false,
                            nosound: false,
                            duration,
                            w,
                            h,
                            preload_prefix_size: None,
                            video_start_ts: None,
                            video_codec: None,
                        })
                    }
                    WebAttributeArg::Audio {
                        duration,
                        title,
                        performer,
                    } => tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
                        voice: false,
                        duration,
                        title,
                        performer,
                        waveform: None,
                    }),
                    WebAttributeArg::Other => return None,
                })
            })
            .collect();
        tl::enums::InputWebDocument::Document(tl::types::InputWebDocument {
            url: self.url,
            size: 0,
            mime_type: self.mime_type,
            attributes,
        })
    }
}

impl InlineMessageKind {
    /// What picking the result sends.
    fn into_tl(
        self,
        entities: Option<Vec<tl::enums::MessageEntity>>,
        reply_markup: Option<tl::enums::ReplyMarkup>,
    ) -> tl::enums::InputBotInlineMessage {
        use tl::enums::InputBotInlineMessage as M;
        match self {
            Self::Auto { message } => M::MediaAuto(tl::types::InputBotInlineMessageMediaAuto {
                invert_media: false,
                message,
                entities,
                reply_markup,
            }),
            Self::Text {
                message,
                no_webpage,
            } => M::Text(tl::types::InputBotInlineMessageText {
                no_webpage,
                invert_media: false,
                message,
                entities,
                reply_markup,
            }),
            Self::Geo {
                point,
                heading,
                period,
                proximity_notification_radius,
            } => M::MediaGeo(tl::types::InputBotInlineMessageMediaGeo {
                geo_point: point.into_tl(),
                heading,
                period,
                proximity_notification_radius,
                reply_markup,
            }),
            Self::Venue {
                point,
                title,
                address,
                provider,
                venue_id,
                venue_type,
            } => M::MediaVenue(tl::types::InputBotInlineMessageMediaVenue {
                geo_point: point.into_tl(),
                title,
                address,
                provider,
                venue_id,
                venue_type,
                reply_markup,
            }),
            Self::Contact {
                phone_number,
                first_name,
                last_name,
                vcard,
            } => M::MediaContact(tl::types::InputBotInlineMessageMediaContact {
                phone_number,
                first_name,
                last_name,
                vcard,
                reply_markup,
            }),
            Self::Game => M::Game(tl::types::InputBotInlineMessageGame { reply_markup }),
            Self::Invoice { invoice } => invoice.into_inline_message(reply_markup),
            Self::Widget {
                widget,
                message,
                invert_media,
            } => widget.into_inline_message(invert_media, message, entities, reply_markup),
            // replaced by the resolved rich message before this point
            Self::Rich { .. } => M::MediaAuto(tl::types::InputBotInlineMessageMediaAuto {
                invert_media: false,
                message: String::new(),
                entities: None,
                reply_markup,
            }),
        }
    }
}

impl InlineResultArg {
    /// The wire result; `entities` are its message's, already resolved, and
    /// `message`, when given, is the message it sends (a rich message).
    fn into_tl(
        self,
        entities: Option<Vec<tl::enums::MessageEntity>>,
        reply_markup: Option<tl::enums::ReplyMarkup>,
        message: Option<tl::enums::InputBotInlineMessage>,
    ) -> CoreResult<tl::enums::InputBotInlineResult> {
        let id = self.id;
        let r#type = self.result_type;
        let send_message = match message {
            Some(message) => message,
            None => self.send_message.kind.into_tl(entities, reply_markup),
        };
        Ok(match self.kind {
            ResultKind::Result {
                title,
                description,
                url,
                thumb,
                content,
            } => tl::enums::InputBotInlineResult::Result(tl::types::InputBotInlineResult {
                id,
                r#type,
                title,
                description,
                url,
                thumb: thumb.map(WebDocumentArg::into_tl),
                content: content.map(WebDocumentArg::into_tl),
                send_message,
            }),
            ResultKind::Photo { file_id } => {
                let file = unpack_sendable_file_id(&file_id)?;
                tl::enums::InputBotInlineResult::Photo(tl::types::InputBotInlineResultPhoto {
                    id,
                    r#type,
                    photo: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                        id: file.id,
                        access_hash: file.access_hash,
                        file_reference: file.file_reference,
                    }),
                    send_message,
                })
            }
            ResultKind::Document {
                file_id,
                title,
                description,
            } => {
                let file = unpack_sendable_file_id(&file_id)?;
                tl::enums::InputBotInlineResult::Document(tl::types::InputBotInlineResultDocument {
                    id,
                    r#type,
                    title,
                    description,
                    document: tl::enums::InputDocument::Document(tl::types::InputDocument {
                        id: file.id,
                        access_hash: file.access_hash,
                        file_reference: file.file_reference,
                    }),
                    send_message,
                })
            }
            ResultKind::Game { short_name } => {
                tl::enums::InputBotInlineResult::Game(tl::types::InputBotInlineResultGame {
                    id,
                    short_name,
                    send_message,
                })
            }
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::file_id::pack_photo_file_id;
    use serde_json::{Value, json};

    fn result(item: Value) -> CoreResult<tl::enums::InputBotInlineResult> {
        serde_json::from_value::<InlineResultArg>(item)
            .unwrap()
            .into_tl(None, None, None)
    }

    fn message(value: Value) -> tl::enums::InputBotInlineMessage {
        serde_json::from_value::<InlineMessageKind>(value)
            .unwrap()
            .into_tl(None, None)
    }

    #[test]
    fn a_url_photo_result_carries_its_web_documents_and_caption() {
        let item = json!({
            "kind": "result", "id": "r1", "type": "photo", "title": "T",
            "thumb": {"url": "https://x/t.jpg", "mime_type": "image/jpeg", "attributes": []},
            "content": {"url": "https://x/p.jpg", "mime_type": "image/jpeg",
                        "attributes": [{"kind": "image_size", "w": 10, "h": 20}]},
            "send_message": {"kind": "auto", "message": "cap"},
        });
        let tl::enums::InputBotInlineResult::Result(result) = result(item).unwrap() else {
            panic!("a plain result");
        };
        assert_eq!(
            (result.id.as_str(), result.r#type.as_str()),
            ("r1", "photo")
        );
        let Some(tl::enums::InputWebDocument::Document(content)) = result.content else {
            panic!("content");
        };
        assert_eq!(content.url, "https://x/p.jpg");
        assert!(matches!(
            content.attributes[0],
            tl::enums::DocumentAttribute::ImageSize(tl::types::DocumentAttributeImageSize {
                w: 10,
                h: 20
            })
        ));
        let tl::enums::InputBotInlineMessage::MediaAuto(message) = result.send_message else {
            panic!("a captioned media message");
        };
        assert_eq!(message.message, "cap");
    }

    #[test]
    fn cached_results_unpack_their_file_id() {
        let file_id = pack_photo_file_id(11, -12, 2, b"ref", "w");
        let item = json!({
            "kind": "photo", "id": "r2", "type": "photo", "file_id": file_id,
            "send_message": {"kind": "text", "message": "hi", "no_webpage": true},
        });
        let tl::enums::InputBotInlineResult::Photo(result) = result(item).unwrap() else {
            panic!("a photo result");
        };
        let tl::enums::InputPhoto::Photo(photo) = result.photo else {
            panic!("an input photo");
        };
        assert_eq!((photo.id, photo.access_hash), (11, -12));
        assert!(matches!(
            result.send_message,
            tl::enums::InputBotInlineMessage::Text(tl::types::InputBotInlineMessageText {
                no_webpage: true,
                ..
            })
        ));
    }

    #[test]
    fn location_venue_and_contact_messages() {
        let geo = json!({"kind": "geo", "latitude": 1.5, "longitude": 2.5, "period": 60});
        assert!(matches!(
            message(geo),
            tl::enums::InputBotInlineMessage::MediaGeo(tl::types::InputBotInlineMessageMediaGeo {
                period: Some(60),
                geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                    accuracy_radius: None,
                    ..
                }),
                ..
            })
        ));
        let accurate = json!({"kind": "geo", "latitude": 1.5, "longitude": 2.5,
                              "accuracy_radius": 30});
        assert!(matches!(
            message(accurate),
            tl::enums::InputBotInlineMessage::MediaGeo(tl::types::InputBotInlineMessageMediaGeo {
                geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                    accuracy_radius: Some(30),
                    ..
                }),
                ..
            })
        ));
        let venue = json!({"kind": "venue", "latitude": 1.0, "longitude": 2.0,
                           "title": "V", "address": "A", "provider": "foursquare"});
        let tl::enums::InputBotInlineMessage::MediaVenue(venue) = message(venue) else {
            panic!("a venue");
        };
        assert_eq!(venue.provider, "foursquare");
        let contact = json!({"kind": "contact", "phone_number": "1", "first_name": "F"});
        assert!(matches!(
            message(contact),
            tl::enums::InputBotInlineMessage::MediaContact(_)
        ));
        let nope = json!({"kind": "nope", "send_message": {"kind": "auto"}});
        assert!(serde_json::from_value::<InlineResultArg>(nope).is_err());
    }
    #[test]
    fn game_results_send_their_game() {
        let item = json!({
            "kind": "game", "id": "g1", "type": "game", "short_name": "tetris",
            "send_message": {"kind": "game"},
        });
        let tl::enums::InputBotInlineResult::Game(game) = result(item).unwrap() else {
            panic!("a game result");
        };
        assert_eq!(
            (game.id.as_str(), game.short_name.as_str()),
            ("g1", "tetris")
        );
        assert!(matches!(
            game.send_message,
            tl::enums::InputBotInlineMessage::Game(_)
        ));
    }

    #[test]
    fn rich_messages_are_taken_out_to_resolve() {
        let item = json!({
            "kind": "result", "id": "1", "type": "article", "title": "t",
            "send_message": {"kind": "rich", "rich_message": {"markdown": "# Hi"}},
        });
        let spec = ResultSpec::new(serde_json::from_value(item).unwrap()).unwrap();
        assert!(spec.rich.is_some());
        let bad = json!({
            "kind": "result", "id": "1", "type": "article",
            "send_message": {"kind": "rich", "rich_message": {"markdown": "a", "html": "b"}},
        });
        assert!(ResultSpec::new(serde_json::from_value(bad).unwrap()).is_err());
    }

    #[test]
    fn widget_messages() {
        let new = json!({"kind": "widget", "html": "<b>w</b>", "width": 250,
                         "allow_queries": true, "message": "cap", "invert_media": true});
        let tl::enums::InputBotInlineMessage::Widget(widget) = message(new) else {
            panic!("a widget");
        };
        assert_eq!((widget.html.as_str(), widget.width), ("<b>w</b>", 250));
        assert!(widget.allow_queries && widget.invert_media);
        assert_eq!(widget.message, "cap");
        let shared = json!({"kind": "widget", "widget_id": 9, "chat_data": "c"});
        let tl::enums::InputBotInlineMessage::WidgetId(widget) = message(shared) else {
            panic!("a shared widget");
        };
        assert_eq!(
            (widget.widget_id, widget.chat_data.as_deref()),
            (9, Some("c"))
        );
    }

    #[test]
    fn invoice_messages() {
        let stars = json!({"kind": "invoice", "title": "T", "description": "D",
                           "payload": "p", "currency": "XTR",
                           "prices": [{"label": "L", "amount": 5}]});
        let tl::enums::InputBotInlineMessage::MediaInvoice(invoice) = message(stars) else {
            panic!("an invoice");
        };
        assert_eq!(
            (invoice.title.as_str(), invoice.provider.as_str()),
            ("T", "")
        );
        assert_eq!(invoice.payload, b"p");
        let tl::enums::Invoice::Invoice(terms) = invoice.invoice;
        assert_eq!(terms.currency, "XTR");
        let card = json!({"kind": "invoice", "title": "T", "description": "D",
                          "payload": "p", "currency": "USD", "provider_token": "tok",
                          "need_email": true, "prices": []});
        let tl::enums::InputBotInlineMessage::MediaInvoice(invoice) = message(card) else {
            panic!("an invoice");
        };
        assert_eq!(invoice.provider, "tok");
        let tl::enums::Invoice::Invoice(terms) = invoice.invoice;
        assert!(terms.email_requested);
    }
}
