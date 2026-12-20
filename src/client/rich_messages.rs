//! Rich messages to send (past Pyrogram 2.0.106): the Bot API's
//! `InputRichMessage` as the Python layer passes it, as the raw
//! `InputRichMessage`. Blocks become Instant View's `PageBlock` tree (as
//! TDLib builds it); Markdown and HTML go as they are, for the server to
//! parse. Media (in media blocks, or named by `tg://photo?id=` links in
//! Markdown and HTML) is uploaded first, and referenced by its id.

use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde::Deserialize;
use serde_json::Value;

use crate::client::bridge::{Arg, CoreResult, err_payload, flag};
use crate::client::context::Ctx;
use crate::client::markup::InlineButtonArg;
use crate::client::media::{AlbumItem, GroupItem, MediaKind, group_item_media};
use crate::client::messaging::is_date_time_format;

/// Rich text as the Bot API has it: a string, a list shown one after
/// another, or a kind tagged by `type`.
#[derive(Deserialize)]
#[serde(untagged)]
pub(crate) enum RichTextArg {
    Plain(String),
    Concat(Vec<RichTextArg>),
    Kind(Box<RichTextKind>),
}

impl Default for RichTextArg {
    fn default() -> Self {
        Self::Plain(String::new())
    }
}

/// The kinds of rich text. Mentions, hashtags, cashtags, bot commands,
/// bank card numbers and TON addresses go as their plain text: the server
/// finds them itself (as TDLib sends them).
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum RichTextKind {
    Bold {
        #[serde(default)]
        text: RichTextArg,
    },
    Italic {
        #[serde(default)]
        text: RichTextArg,
    },
    Underline {
        #[serde(default)]
        text: RichTextArg,
    },
    Strikethrough {
        #[serde(default)]
        text: RichTextArg,
    },
    Spoiler {
        #[serde(default)]
        text: RichTextArg,
    },
    Subscript {
        #[serde(default)]
        text: RichTextArg,
    },
    Superscript {
        #[serde(default)]
        text: RichTextArg,
    },
    Marked {
        #[serde(default)]
        text: RichTextArg,
    },
    Code {
        #[serde(default)]
        text: RichTextArg,
    },
    DateTime {
        #[serde(default)]
        text: RichTextArg,
        unix_time: i32,
        #[serde(default)]
        date_time_format: Option<String>,
    },
    TextMention {
        #[serde(default)]
        text: RichTextArg,
        user: i64,
    },
    CustomEmoji {
        custom_emoji_id: String,
        alternative_text: String,
    },
    MathematicalExpression {
        expression: String,
    },
    Url {
        #[serde(default)]
        text: RichTextArg,
        url: String,
    },
    EmailAddress {
        #[serde(default)]
        text: RichTextArg,
        email_address: String,
    },
    PhoneNumber {
        #[serde(default)]
        text: RichTextArg,
        phone_number: String,
    },
    BankCardNumber {
        #[serde(default)]
        text: RichTextArg,
    },
    TonAddress {
        #[serde(default)]
        text: RichTextArg,
    },
    Mention {
        #[serde(default)]
        text: RichTextArg,
    },
    Hashtag {
        #[serde(default)]
        text: RichTextArg,
    },
    Cashtag {
        #[serde(default)]
        text: RichTextArg,
    },
    BotCommand {
        #[serde(default)]
        text: RichTextArg,
    },
    Button {
        button: Box<RichButtonArg>,
    },
    Anchor {
        name: String,
    },
    AnchorLink {
        #[serde(default)]
        text: RichTextArg,
        anchor_name: String,
    },
    Reference {
        #[serde(default)]
        text: RichTextArg,
        name: String,
    },
    ReferenceLink {
        #[serde(default)]
        text: RichTextArg,
        reference_name: String,
    },
}

/// A button in a rich message (`RichMessageButton`): its rich `text`, its
/// `style`, and what it does as an inline keyboard button (`button`).
#[derive(Deserialize)]
pub(crate) struct RichButtonArg {
    #[serde(default)]
    text: RichTextArg,
    #[serde(default)]
    style: Option<String>,
    button: InlineButtonArg,
}

/// A block caption (`RichBlockCaption`).
#[derive(Deserialize)]
pub(crate) struct CaptionArg {
    #[serde(default)]
    text: RichTextArg,
    #[serde(default)]
    credit: Option<RichTextArg>,
}

/// A table cell (`RichBlockTableCell`).
#[derive(Deserialize)]
pub(crate) struct CellArg {
    #[serde(default)]
    text: Option<RichTextArg>,
    #[serde(default, deserialize_with = "flag")]
    is_header: bool,
    #[serde(default)]
    colspan: Option<i32>,
    #[serde(default)]
    rowspan: Option<i32>,
    #[serde(default)]
    align: Option<String>,
    #[serde(default)]
    valign: Option<String>,
}

/// A list item (`InputRichBlockListItem`); items with a label `type` make an
/// ordered list.
#[derive(Deserialize)]
pub(crate) struct ListItemArg {
    #[serde(default)]
    blocks: Vec<RichBlockArg>,
    #[serde(default, deserialize_with = "flag")]
    has_checkbox: bool,
    #[serde(default, deserialize_with = "flag")]
    is_checked: bool,
    #[serde(default)]
    value: Option<i32>,
    #[serde(default)]
    r#type: Option<String>,
}

/// A map's center.
#[derive(Deserialize)]
pub(crate) struct LocationArg {
    latitude: f64,
    longitude: f64,
}

/// A block to send (`InputRichBlock`). Media blocks name their media by its
/// index in the media list sent beside the message.
#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub(crate) enum RichBlockArg {
    Paragraph {
        #[serde(default)]
        text: RichTextArg,
    },
    Heading {
        #[serde(default)]
        text: RichTextArg,
        size: i32,
    },
    Pre {
        #[serde(default)]
        text: RichTextArg,
        #[serde(default)]
        language: Option<String>,
    },
    Footer {
        #[serde(default)]
        text: RichTextArg,
    },
    Divider,
    MathematicalExpression {
        expression: String,
    },
    Anchor {
        name: String,
    },
    List {
        items: Vec<ListItemArg>,
    },
    Blockquote {
        #[serde(default)]
        blocks: Vec<RichBlockArg>,
        #[serde(default)]
        credit: Option<RichTextArg>,
    },
    ExpandableBlockquote {
        #[serde(default)]
        blocks: Vec<RichBlockArg>,
        #[serde(default)]
        credit: Option<RichTextArg>,
    },
    Pullquote {
        #[serde(default)]
        text: RichTextArg,
        #[serde(default)]
        credit: Option<RichTextArg>,
    },
    Collage {
        #[serde(default)]
        blocks: Vec<RichBlockArg>,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Slideshow {
        #[serde(default)]
        blocks: Vec<RichBlockArg>,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Table {
        #[serde(default)]
        cells: Vec<Vec<CellArg>>,
        #[serde(default, deserialize_with = "flag")]
        is_bordered: bool,
        #[serde(default, deserialize_with = "flag")]
        is_striped: bool,
        #[serde(default, deserialize_with = "flag")]
        is_compact: bool,
        #[serde(default)]
        caption: Option<RichTextArg>,
    },
    Details {
        #[serde(default)]
        summary: RichTextArg,
        #[serde(default)]
        blocks: Vec<RichBlockArg>,
        #[serde(default, deserialize_with = "flag")]
        is_open: bool,
    },
    Map {
        location: LocationArg,
        #[serde(default)]
        zoom: Option<i32>,
        #[serde(default)]
        width: Option<i32>,
        #[serde(default)]
        height: Option<i32>,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Buttons {
        buttons: Vec<RichButtonArg>,
        #[serde(default)]
        align: Option<String>,
    },
    Animation {
        animation: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Audio {
        audio: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Document {
        document: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Photo {
        photo: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Video {
        video: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    VoiceNote {
        voice_note: usize,
        #[serde(default)]
        caption: Option<CaptionArg>,
    },
    Thinking {
        #[serde(default)]
        text: RichTextArg,
    },
}

/// Media named in Markdown or HTML by a `tg://photo?id=...` (`video`,
/// `audio`, `document`) link: its `id` there, and its index in the media
/// list.
#[derive(Deserialize)]
pub(crate) struct RichMediaArg {
    id: String,
    media: usize,
}

/// A rich message to send (`InputRichMessage`): exactly one of `blocks`,
/// `html` and `markdown`.
#[derive(Deserialize)]
pub(crate) struct InputRichMessageArg {
    #[serde(default)]
    blocks: Option<Vec<RichBlockArg>>,
    #[serde(default)]
    html: Option<String>,
    #[serde(default)]
    markdown: Option<String>,
    #[serde(default)]
    media: Vec<RichMediaArg>,
    #[serde(default, deserialize_with = "flag")]
    is_rtl: bool,
    #[serde(default, deserialize_with = "flag")]
    skip_entity_detection: bool,
}

fn config(message: impl Into<String>) -> Value {
    err_payload("config", message.into())
}

/// An uploaded file a rich message refers to, and whether its block
/// covers it with a spoiler.
enum Uploaded {
    Photo(tl::types::InputPhoto, bool),
    Document(tl::types::InputDocument, bool),
}

/// What building the raw blocks collects: the photos, documents and
/// mentioned users they refer to.
#[derive(Default)]
struct Refs<'a> {
    media: &'a [Uploaded],
    photos: Vec<tl::enums::InputPhoto>,
    documents: Vec<tl::enums::InputDocument>,
    users: Vec<i64>,
}

impl Refs<'_> {
    /// The id of media item `index`, listed among the message's photos or
    /// documents.
    fn media_id(&mut self, index: usize, photo: bool) -> CoreResult<(i64, bool)> {
        let item = self
            .media
            .get(index)
            .ok_or_else(|| config(format!("no media at index {index}")))?;
        Ok(match (item, photo) {
            (Uploaded::Photo(p, spoiler), true) => {
                if !self
                    .photos
                    .iter()
                    .any(|x| matches!(x, tl::enums::InputPhoto::Photo(q) if q.id == p.id))
                {
                    self.photos.push(tl::enums::InputPhoto::Photo(p.clone()));
                }
                (p.id, *spoiler)
            }
            (Uploaded::Document(d, spoiler), false) => {
                if !self
                    .documents
                    .iter()
                    .any(|x| matches!(x, tl::enums::InputDocument::Document(q) if q.id == d.id))
                {
                    self.documents
                        .push(tl::enums::InputDocument::Document(d.clone()));
                }
                (d.id, *spoiler)
            }
            _ => return Err(config("a media block holds media of another kind")),
        })
    }
}

fn empty_text() -> tl::enums::RichText {
    tl::enums::RichText::TextEmpty
}

impl RichTextArg {
    /// The raw rich text; `users` collects the users it mentions.
    pub(crate) fn to_tl(&self, users: &mut Vec<i64>) -> CoreResult<tl::enums::RichText> {
        use tl::enums::RichText as R;
        Ok(match self {
            Self::Plain(text) if text.is_empty() => R::TextEmpty,
            Self::Plain(text) => R::TextPlain(tl::types::TextPlain { text: text.clone() }),
            Self::Concat(texts) if texts.is_empty() => R::TextEmpty,
            Self::Concat(texts) => R::TextConcat(tl::types::TextConcat {
                texts: texts
                    .iter()
                    .map(|text| text.to_tl(users))
                    .collect::<CoreResult<_>>()?,
            }),
            Self::Kind(kind) => kind.to_tl(users)?,
        })
    }

    fn optional_tl(
        text: Option<&RichTextArg>,
        users: &mut Vec<i64>,
    ) -> CoreResult<tl::enums::RichText> {
        text.map_or(Ok(empty_text()), |text| text.to_tl(users))
    }
}

impl RichTextKind {
    fn to_tl(&self, users: &mut Vec<i64>) -> CoreResult<tl::enums::RichText> {
        use tl::enums::RichText as R;
        Ok(match self {
            Self::Bold { text } => R::TextBold(Box::new(tl::types::TextBold {
                text: text.to_tl(users)?,
            })),
            Self::Italic { text } => R::TextItalic(Box::new(tl::types::TextItalic {
                text: text.to_tl(users)?,
            })),
            Self::Underline { text } => R::TextUnderline(Box::new(tl::types::TextUnderline {
                text: text.to_tl(users)?,
            })),
            Self::Strikethrough { text } => R::TextStrike(Box::new(tl::types::TextStrike {
                text: text.to_tl(users)?,
            })),
            Self::Spoiler { text } => R::TextSpoiler(Box::new(tl::types::TextSpoiler {
                text: text.to_tl(users)?,
            })),
            Self::Subscript { text } => R::TextSubscript(Box::new(tl::types::TextSubscript {
                text: text.to_tl(users)?,
            })),
            Self::Superscript { text } => {
                R::TextSuperscript(Box::new(tl::types::TextSuperscript {
                    text: text.to_tl(users)?,
                }))
            }
            Self::Marked { text } => R::TextMarked(Box::new(tl::types::TextMarked {
                text: text.to_tl(users)?,
            })),
            Self::Code { text } => R::TextFixed(Box::new(tl::types::TextFixed {
                text: text.to_tl(users)?,
            })),
            Self::DateTime {
                text,
                unix_time,
                date_time_format,
            } => {
                let format = date_time_format.clone().unwrap_or_default();
                if !is_date_time_format(&format) {
                    return Err(config(format!("invalid date_time_format {format:?}")));
                }
                R::TextDate(Box::new(tl::types::TextDate {
                    relative: format == "r",
                    short_time: format.contains('t'),
                    long_time: format.contains('T'),
                    short_date: format.contains('d'),
                    long_date: format.contains('D'),
                    day_of_week: format.contains('w'),
                    text: text.to_tl(users)?,
                    date: *unix_time,
                }))
            }
            Self::TextMention { text, user } => {
                if !users.contains(user) {
                    users.push(*user);
                }
                R::TextMentionName(Box::new(tl::types::TextMentionName {
                    text: text.to_tl(users)?,
                    user_id: *user,
                }))
            }
            Self::CustomEmoji {
                custom_emoji_id,
                alternative_text,
            } => R::TextCustomEmoji(tl::types::TextCustomEmoji {
                document_id: custom_emoji_id
                    .parse()
                    .map_err(|_| config(format!("invalid custom emoji id {custom_emoji_id:?}")))?,
                alt: alternative_text.clone(),
            }),
            Self::MathematicalExpression { expression } => R::TextMath(tl::types::TextMath {
                source: expression.clone(),
            }),
            Self::Url { text, url } => R::TextUrl(Box::new(tl::types::TextUrl {
                text: text.to_tl(users)?,
                url: url.clone(),
                webpage_id: 0,
            })),
            Self::EmailAddress {
                text,
                email_address,
            } => R::TextEmail(Box::new(tl::types::TextEmail {
                text: text.to_tl(users)?,
                email: email_address.clone(),
            })),
            Self::PhoneNumber { text, phone_number } => {
                R::TextPhone(Box::new(tl::types::TextPhone {
                    text: text.to_tl(users)?,
                    phone: phone_number.clone(),
                }))
            }
            Self::BankCardNumber { text }
            | Self::TonAddress { text }
            | Self::Mention { text }
            | Self::Hashtag { text }
            | Self::Cashtag { text }
            | Self::BotCommand { text } => text.to_tl(users)?,
            Self::Button { button } => {
                let (text, r#type, style) = button.to_tl(users)?;
                R::TextButton(Box::new(tl::types::TextButton {
                    text,
                    r#type,
                    style,
                }))
            }
            Self::Anchor { name } => R::TextAnchor(Box::new(tl::types::TextAnchor {
                text: empty_text(),
                name: name.clone(),
            })),
            Self::Reference { text, name } => R::TextAnchor(Box::new(tl::types::TextAnchor {
                text: text.to_tl(users)?,
                name: name.clone(),
            })),
            Self::AnchorLink { text, anchor_name } => R::TextUrl(Box::new(tl::types::TextUrl {
                text: text.to_tl(users)?,
                url: format!("#{}", url_encode(anchor_name)),
                webpage_id: 0,
            })),
            Self::ReferenceLink {
                text,
                reference_name,
            } => R::TextUrl(Box::new(tl::types::TextUrl {
                text: text.to_tl(users)?,
                url: format!("#{}", url_encode(reference_name)),
                webpage_id: 0,
            })),
        })
    }
}

/// Percent-encode what isn't a URL-safe character, as TDLib's
/// `url_encode` does for anchor links.
fn url_encode(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    for byte in text.bytes() {
        if byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~') {
            out.push(byte as char);
        } else {
            out.push_str(&format!("%{byte:02X}"));
        }
    }
    out
}

impl RichButtonArg {
    fn to_tl(
        &self,
        users: &mut Vec<i64>,
    ) -> CoreResult<(
        tl::enums::RichText,
        tl::enums::InlineButtonType,
        Option<tl::enums::RichButtonStyle>,
    )> {
        let r#type = self
            .button
            .button_type()
            .map_err(|e| config(e.to_string()))?;
        let style = match self.style.as_deref() {
            None => None,
            Some(style @ ("primary" | "danger" | "success" | "link")) => Some(
                tl::enums::RichButtonStyle::Style(tl::types::RichButtonStyle {
                    bg_primary: style == "primary",
                    bg_danger: style == "danger",
                    bg_success: style == "success",
                    link: style == "link",
                }),
            ),
            Some(other) => {
                return Err(config(format!(
                    "unknown button style {other:?}: use \"primary\", \"danger\", \"success\" or \"link\""
                )));
            }
        };
        Ok((self.text.to_tl(users)?, r#type, style))
    }
}

impl CaptionArg {
    fn to_tl(
        caption: Option<&CaptionArg>,
        users: &mut Vec<i64>,
    ) -> CoreResult<tl::enums::PageCaption> {
        Ok(tl::enums::PageCaption::Caption(match caption {
            Some(caption) => tl::types::PageCaption {
                text: caption.text.to_tl(users)?,
                credit: RichTextArg::optional_tl(caption.credit.as_ref(), users)?,
            },
            None => tl::types::PageCaption {
                text: empty_text(),
                credit: empty_text(),
            },
        }))
    }
}

impl CellArg {
    fn to_tl(&self, users: &mut Vec<i64>) -> CoreResult<tl::enums::PageTableCell> {
        let align = self.align.as_deref().unwrap_or("left");
        let valign = self.valign.as_deref().unwrap_or("top");
        if !matches!(align, "left" | "center" | "right") {
            return Err(config(format!("invalid cell align {align:?}")));
        }
        if !matches!(valign, "top" | "middle" | "bottom") {
            return Err(config(format!("invalid cell valign {valign:?}")));
        }
        Ok(tl::enums::PageTableCell::Cell(tl::types::PageTableCell {
            header: self.is_header,
            align_center: align == "center",
            align_right: align == "right",
            valign_middle: valign == "middle",
            valign_bottom: valign == "bottom",
            text: self
                .text
                .as_ref()
                .map(|text| text.to_tl(users))
                .transpose()?,
            colspan: self.colspan.filter(|&span| span > 1),
            rowspan: self.rowspan.filter(|&span| span > 1),
        }))
    }
}

/// The label of the item numbered `num` in an ordered list of `kind`, as
/// TDLib sends it.
fn ordered_label(num: i32, kind: &str) -> String {
    crate::convert::ordered_list_label(num, kind)
}

fn blocks_tl(
    blocks: &[RichBlockArg],
    refs: &mut Refs<'_>,
) -> CoreResult<Vec<tl::enums::PageBlock>> {
    blocks.iter().map(|block| block.to_tl(refs)).collect()
}

impl RichBlockArg {
    fn to_tl(&self, refs: &mut Refs<'_>) -> CoreResult<tl::enums::PageBlock> {
        use tl::enums::PageBlock as B;
        Ok(match self {
            Self::Paragraph { text } => B::Paragraph(tl::types::PageBlockParagraph {
                text: text.to_tl(&mut refs.users)?,
            }),
            Self::Heading { text, size } => {
                let text = text.to_tl(&mut refs.users)?;
                match size {
                    1 => B::Heading1(tl::types::PageBlockHeading1 { text }),
                    2 => B::Heading2(tl::types::PageBlockHeading2 { text }),
                    3 => B::Heading3(tl::types::PageBlockHeading3 { text }),
                    4 => B::Heading4(tl::types::PageBlockHeading4 { text }),
                    5 => B::Heading5(tl::types::PageBlockHeading5 { text }),
                    6 => B::Heading6(tl::types::PageBlockHeading6 { text }),
                    _ => return Err(config(format!("invalid heading size {size}: use 1 to 6"))),
                }
            }
            Self::Pre { text, language } => B::Preformatted(tl::types::PageBlockPreformatted {
                text: text.to_tl(&mut refs.users)?,
                language: language.clone().unwrap_or_default(),
            }),
            Self::Footer { text } => B::Footer(tl::types::PageBlockFooter {
                text: text.to_tl(&mut refs.users)?,
            }),
            Self::Thinking { text } => B::Thinking(tl::types::PageBlockThinking {
                text: text.to_tl(&mut refs.users)?,
            }),
            Self::Divider => B::Divider,
            Self::MathematicalExpression { expression } => B::Math(tl::types::PageBlockMath {
                source: expression.clone(),
            }),
            Self::Anchor { name } => B::Anchor(tl::types::PageBlockAnchor { name: name.clone() }),
            Self::List { items } => list_tl(items, refs)?,
            Self::Blockquote { blocks, credit } | Self::ExpandableBlockquote { blocks, credit } => {
                let caption = RichTextArg::optional_tl(credit.as_ref(), &mut refs.users)?;
                B::BlockquoteBlocks(tl::types::PageBlockBlockquoteBlocks {
                    collapsed: matches!(self, Self::ExpandableBlockquote { .. }),
                    blocks: blocks_tl(blocks, refs)?,
                    caption,
                })
            }
            Self::Pullquote { text, credit } => B::Pullquote(tl::types::PageBlockPullquote {
                text: text.to_tl(&mut refs.users)?,
                caption: RichTextArg::optional_tl(credit.as_ref(), &mut refs.users)?,
            }),
            Self::Collage { blocks, caption } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                B::Collage(tl::types::PageBlockCollage {
                    items: blocks_tl(blocks, refs)?,
                    caption,
                })
            }
            Self::Slideshow { blocks, caption } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                B::Slideshow(tl::types::PageBlockSlideshow {
                    items: blocks_tl(blocks, refs)?,
                    caption,
                })
            }
            Self::Table {
                cells,
                is_bordered,
                is_striped,
                is_compact,
                caption,
            } => B::Table(tl::types::PageBlockTable {
                bordered: *is_bordered,
                striped: *is_striped,
                compact: *is_compact,
                title: RichTextArg::optional_tl(caption.as_ref(), &mut refs.users)?,
                rows: cells
                    .iter()
                    .map(|row| {
                        Ok(tl::enums::PageTableRow::Row(tl::types::PageTableRow {
                            cells: row
                                .iter()
                                .map(|cell| cell.to_tl(&mut refs.users))
                                .collect::<CoreResult<_>>()?,
                        }))
                    })
                    .collect::<CoreResult<_>>()?,
            }),
            Self::Details {
                summary,
                blocks,
                is_open,
            } => {
                let title = summary.to_tl(&mut refs.users)?;
                B::Details(tl::types::PageBlockDetails {
                    open: *is_open,
                    blocks: blocks_tl(blocks, refs)?,
                    title,
                })
            }
            Self::Map {
                location,
                zoom,
                width,
                height,
                caption,
            } => {
                let (zoom, w, h) = (zoom.unwrap_or(0), width.unwrap_or(0), height.unwrap_or(0));
                if !(0..25).contains(&zoom)
                    || !(0..=10000).contains(&w)
                    || !(0..=10000).contains(&h)
                    || w + h > 10000
                    || w > h * 20
                    || h > w * 20
                {
                    return Err(config("invalid map zoom or size"));
                }
                B::InputPageBlockMap(tl::types::InputPageBlockMap {
                    geo: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                        lat: location.latitude,
                        long: location.longitude,
                        accuracy_radius: None,
                    }),
                    zoom,
                    w,
                    h,
                    caption: CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?,
                })
            }
            Self::Buttons { buttons, align } => {
                if buttons.is_empty() {
                    return Err(config("a button row needs a button"));
                }
                let align = align.as_deref();
                if let Some(other) = align.filter(|a| !matches!(*a, "left" | "center" | "right")) {
                    return Err(config(format!("invalid button row align {other:?}")));
                }
                B::ButtonRow(tl::types::PageBlockButtonRow {
                    align_left: align == Some("left"),
                    align_center: align == Some("center"),
                    align_right: align == Some("right"),
                    buttons: buttons
                        .iter()
                        .map(|button| {
                            let (text, r#type, style) = button.to_tl(&mut refs.users)?;
                            Ok(tl::enums::PageButton::Button(tl::types::PageButton {
                                text,
                                r#type,
                                style,
                            }))
                        })
                        .collect::<CoreResult<_>>()?,
                })
            }
            Self::Photo { photo, caption } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                let (photo_id, spoiler) = refs.media_id(*photo, true)?;
                B::Photo(tl::types::PageBlockPhoto {
                    spoiler,
                    photo_id,
                    caption,
                    url: None,
                    webpage_id: None,
                })
            }
            // an animation plays by itself, in a loop (as TDLib sends it)
            Self::Animation {
                animation: index,
                caption,
            }
            | Self::Video {
                video: index,
                caption,
            } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                let animation = matches!(self, Self::Animation { .. });
                let (video_id, spoiler) = refs.media_id(*index, false)?;
                B::Video(tl::types::PageBlockVideo {
                    autoplay: animation,
                    r#loop: animation,
                    spoiler,
                    video_id,
                    caption,
                })
            }
            Self::Audio {
                audio: index,
                caption,
            }
            | Self::VoiceNote {
                voice_note: index,
                caption,
            } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                let (audio_id, _) = refs.media_id(*index, false)?;
                B::Audio(tl::types::PageBlockAudio { audio_id, caption })
            }
            Self::Document { document, caption } => {
                let caption = CaptionArg::to_tl(caption.as_ref(), &mut refs.users)?;
                let (document_id, _) = refs.media_id(*document, false)?;
                B::Document(tl::types::PageBlockDocument {
                    document_id,
                    caption,
                })
            }
        })
    }
}

/// A list: ordered when its items have label types (as numbered labels,
/// counting on from the previous item where a value is left out),
/// unordered otherwise.
fn list_tl(items: &[ListItemArg], refs: &mut Refs<'_>) -> CoreResult<tl::enums::PageBlock> {
    if items.is_empty() {
        return Err(config("a list needs an item"));
    }
    let ordered = items[0].r#type.as_deref().is_some_and(|t| !t.is_empty());
    if items
        .iter()
        .any(|item| item.r#type.as_deref().is_some_and(|t| !t.is_empty()) != ordered)
    {
        return Err(config("a list must be either ordered or unordered"));
    }
    if !ordered {
        return Ok(tl::enums::PageBlock::List(tl::types::PageBlockList {
            items: items
                .iter()
                .map(|item| {
                    Ok(tl::enums::PageListItem::Blocks(
                        tl::types::PageListItemBlocks {
                            checkbox: item.has_checkbox,
                            checked: item.has_checkbox && item.is_checked,
                            blocks: blocks_tl(&item.blocks, refs)?,
                        },
                    ))
                })
                .collect::<CoreResult<_>>()?,
        }));
    }
    let mut next = 1;
    let mut out = Vec::with_capacity(items.len());
    for item in items {
        let kind = item.r#type.clone().unwrap_or_default();
        if !matches!(kind.as_str(), "a" | "A" | "i" | "I" | "1") {
            return Err(config(format!("invalid list item type {kind:?}")));
        }
        let value = item.value.unwrap_or(next);
        next = value + 1;
        out.push(tl::enums::PageListOrderedItem::Blocks(
            tl::types::PageListOrderedItemBlocks {
                checkbox: item.has_checkbox,
                checked: item.has_checkbox && item.is_checked,
                num: Some(ordered_label(value, &kind)),
                blocks: blocks_tl(&item.blocks, refs)?,
                value: Some(value),
                r#type: Some(kind),
            },
        ));
    }
    Ok(tl::enums::PageBlock::OrderedList(
        tl::types::PageBlockOrderedList {
            reversed: false,
            items: out,
            start: Some(0),
            r#type: None,
        },
    ))
}

/// A rich message to send, its media parsed out of the Python values.
pub(crate) struct RichSend {
    arg: InputRichMessageArg,
    media: Vec<GroupItem>,
}

impl RichSend {
    /// Parse the message and the media its blocks or links name (each a
    /// `(media, thumb, meta)` tuple, as album members are).
    pub(crate) fn new(
        Arg(arg): Arg<InputRichMessageArg>,
        media: Option<Vec<AlbumItem>>,
    ) -> PyResult<Self> {
        let sources = [
            arg.blocks.is_some(),
            arg.html.is_some(),
            arg.markdown.is_some(),
        ];
        if sources.iter().filter(|&&set| set).count() != 1 {
            return Err(crate::client::bridge::config_err(
                "a rich message needs exactly one of blocks, html and markdown",
            ));
        }
        let media = GroupItem::parse_all(
            media.unwrap_or_default(),
            None,
            None,
            "a rich message",
            |kind| !matches!(kind, MediaKind::Sticker | MediaKind::VideoNote),
        )?;
        Ok(Self { arg, media })
    }

    /// The raw message, its media uploaded first (to `chat_id`'s peer, or
    /// the account's own for an inline message, or through `business`) and
    /// its mentioned users resolved.
    pub(crate) async fn input(
        self,
        ctx: &Ctx,
        chat_id: Option<i64>,
        business: Option<&str>,
    ) -> CoreResult<tl::enums::InputRichMessage> {
        let mut uploaded = Vec::with_capacity(self.media.len());
        if !self.media.is_empty() {
            let peer: tl::enums::InputPeer = match chat_id {
                Some(chat_id) => ctx.peer_ref(chat_id).await?.into(),
                None => tl::enums::InputPeer::PeerSelf,
            };
            for item in self.media {
                let spoiler = item.fields.spoiler;
                let media =
                    group_item_media(ctx, chat_id.unwrap_or(0), &peer, item, business).await?;
                uploaded.push(match media {
                    tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                        id: tl::enums::InputPhoto::Photo(photo),
                        ..
                    }) => Uploaded::Photo(photo, spoiler),
                    tl::enums::InputMedia::Document(tl::types::InputMediaDocument {
                        id: tl::enums::InputDocument::Document(document),
                        ..
                    }) => Uploaded::Document(document, spoiler),
                    _ => return Err(config("the media of a rich message didn't upload")),
                });
            }
        }
        let arg = self.arg;
        let files = || -> CoreResult<Option<Vec<tl::enums::InputRichFile>>> {
            if arg.media.is_empty() {
                return Ok(None);
            }
            arg.media
                .iter()
                .map(|item| match uploaded.get(item.media) {
                    Some(Uploaded::Photo(photo, _)) => Ok(tl::enums::InputRichFile::Photo(
                        tl::types::InputRichFilePhoto {
                            id: item.id.clone(),
                            photo: tl::enums::InputPhoto::Photo(photo.clone()),
                        },
                    )),
                    Some(Uploaded::Document(document, _)) => Ok(
                        tl::enums::InputRichFile::Document(tl::types::InputRichFileDocument {
                            id: item.id.clone(),
                            document: tl::enums::InputDocument::Document(document.clone()),
                        }),
                    ),
                    None => Err(config(format!("no media at index {}", item.media))),
                })
                .collect::<CoreResult<_>>()
                .map(Some)
        };
        if let Some(markdown) = &arg.markdown {
            return Ok(tl::enums::InputRichMessage::Markdown(
                tl::types::InputRichMessageMarkdown {
                    rtl: arg.is_rtl,
                    noautolink: arg.skip_entity_detection,
                    markdown: markdown.clone(),
                    files: files()?,
                },
            ));
        }
        if let Some(html) = &arg.html {
            return Ok(tl::enums::InputRichMessage::Html(
                tl::types::InputRichMessageHtml {
                    rtl: arg.is_rtl,
                    noautolink: arg.skip_entity_detection,
                    html: html.clone(),
                    files: files()?,
                },
            ));
        }
        let mut refs = Refs {
            media: &uploaded,
            ..Refs::default()
        };
        let blocks = blocks_tl(arg.blocks.as_deref().unwrap_or_default(), &mut refs)?;
        let mut users = Vec::with_capacity(refs.users.len());
        for user_id in &refs.users {
            users.push(ctx.peer_ref(*user_id).await?.into());
        }
        Ok(tl::enums::InputRichMessage::Message(
            tl::types::InputRichMessage {
                rtl: arg.is_rtl,
                noautolink: arg.skip_entity_detection,
                blocks,
                photos: (!refs.photos.is_empty()).then_some(refs.photos),
                documents: (!refs.documents.is_empty()).then_some(refs.documents),
                users: (!users.is_empty()).then_some(users),
            },
        ))
    }
}

/// Quoted rich texts (`quote_rich_texts`) as raw rich texts.
pub(crate) fn quote_rich_texts(texts: &[RichTextArg]) -> CoreResult<Vec<tl::enums::RichText>> {
    let mut users = Vec::new();
    texts.iter().map(|text| text.to_tl(&mut users)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn blocks(value: Value) -> (Vec<tl::enums::PageBlock>, Vec<i64>) {
        let arg: Vec<RichBlockArg> = serde_json::from_value(value).unwrap();
        let mut refs = Refs::default();
        let blocks = blocks_tl(&arg, &mut refs).unwrap();
        (blocks, refs.users)
    }

    #[test]
    fn texts_and_blocks_become_page_blocks() {
        let (out, users) = blocks(json!([
            {"type": "heading", "text": "T", "size": 3},
            {"type": "paragraph", "text": [
                "a",
                {"type": "bold", "text": {"type": "text_mention", "text": "u", "user": 9}},
                {"type": "mention", "text": "@x", "username": "x"},
                {"type": "anchor_link", "text": "up", "anchor_name": "café"},
                {"type": "date_time", "text": "d", "unix_time": 5, "date_time_format": "wDT"},
                {"type": "custom_emoji", "custom_emoji_id": "12", "alternative_text": "🙂"},
            ]},
            {"type": "divider"},
            {"type": "expandable_blockquote", "blocks": [{"type": "paragraph", "text": "q"}]},
            {"type": "table", "cells": [[{"text": "c", "align": "center", "colspan": 2}]], "is_striped": true},
            {"type": "map", "location": {"latitude": 1.5, "longitude": 2.5}, "zoom": 3},
        ]));
        assert_eq!(users, vec![9]);
        assert!(matches!(&out[0], tl::enums::PageBlock::Heading3(_)));
        let tl::enums::PageBlock::Paragraph(paragraph) = &out[1] else {
            panic!("a paragraph");
        };
        let tl::enums::RichText::TextConcat(concat) = &paragraph.text else {
            panic!("a concatenation");
        };
        assert!(matches!(&concat.texts[2], tl::enums::RichText::TextPlain(t) if t.text == "@x"));
        assert!(
            matches!(&concat.texts[3], tl::enums::RichText::TextUrl(t) if t.url == "#caf%C3%A9")
        );
        assert!(matches!(
            &concat.texts[4],
            tl::enums::RichText::TextDate(d) if d.day_of_week && d.long_date && d.long_time && !d.relative
        ));
        assert!(
            matches!(&concat.texts[5], tl::enums::RichText::TextCustomEmoji(e) if e.document_id == 12)
        );
        assert!(matches!(&out[3], tl::enums::PageBlock::BlockquoteBlocks(b) if b.collapsed));
        let tl::enums::PageBlock::Table(table) = &out[4] else {
            panic!("a table");
        };
        assert!(table.striped && !table.bordered);
        let tl::enums::PageTableRow::Row(row) = &table.rows[0];
        let tl::enums::PageTableCell::Cell(cell) = &row.cells[0];
        assert!(cell.align_center && !cell.valign_middle && cell.colspan == Some(2));
        assert!(matches!(&out[5], tl::enums::PageBlock::InputPageBlockMap(m) if m.zoom == 3));
    }

    #[test]
    fn lists_and_buttons() {
        let (out, _) = blocks(json!([
            {"type": "list", "items": [
                {"blocks": [{"type": "paragraph", "text": "a"}], "type": "I", "value": 4},
                {"blocks": [], "type": "I", "has_checkbox": true, "is_checked": true},
            ]},
            {"type": "list", "items": [{"blocks": [], "has_checkbox": true}]},
            {"type": "buttons", "align": "right", "buttons": [
                {"text": "Go", "style": "link", "button": {"text": "", "callback_data": "go"}},
            ]},
        ]));
        let tl::enums::PageBlock::OrderedList(list) = &out[0] else {
            panic!("an ordered list");
        };
        let labels: Vec<_> = list
            .items
            .iter()
            .map(|item| match item {
                tl::enums::PageListOrderedItem::Blocks(i) => (i.num.clone(), i.value, i.checked),
                tl::enums::PageListOrderedItem::Text(_) => panic!("blocks items"),
            })
            .collect();
        assert_eq!(
            labels,
            vec![
                (Some("IV.".into()), Some(4), false),
                (Some("V.".into()), Some(5), true)
            ]
        );
        assert!(matches!(&out[1], tl::enums::PageBlock::List(l) if l.items.len() == 1));
        let tl::enums::PageBlock::ButtonRow(row) = &out[2] else {
            panic!("a button row");
        };
        assert!(row.align_right);
        let tl::enums::PageButton::Button(button) = &row.buttons[0];
        assert!(
            matches!(&button.r#type, tl::enums::InlineButtonType::Callback(c) if c.data == b"go")
        );
        assert!(matches!(&button.style, Some(tl::enums::RichButtonStyle::Style(s)) if s.link));
    }

    #[test]
    fn bad_blocks_are_refused() {
        for bad in [
            json!([{"type": "heading", "text": "x", "size": 7}]),
            json!([{"type": "list", "items": []}]),
            json!([{"type": "list", "items": [{"type": "1"}, {}]}]),
            json!([{"type": "photo", "photo": 0}]),
            json!([{"type": "paragraph", "text": {"type": "date_time", "unix_time": 1, "date_time_format": "x"}}]),
            json!([{"type": "map", "location": {"latitude": 0, "longitude": 0}, "zoom": 30}]),
        ] {
            let arg: Vec<RichBlockArg> = serde_json::from_value(bad.clone()).unwrap();
            assert!(blocks_tl(&arg, &mut Refs::default()).is_err(), "{bad}");
        }
    }

    #[test]
    fn media_blocks_list_their_files_once() {
        let media = [
            Uploaded::Photo(
                tl::types::InputPhoto {
                    id: 1,
                    access_hash: 2,
                    file_reference: vec![],
                },
                true,
            ),
            Uploaded::Document(
                tl::types::InputDocument {
                    id: 3,
                    access_hash: 4,
                    file_reference: vec![],
                },
                false,
            ),
        ];
        let arg: Vec<RichBlockArg> = serde_json::from_value(json!([
            {"type": "collage", "blocks": [
                {"type": "photo", "photo": 0, "caption": {"text": "p", "credit": "me"}},
                {"type": "video", "video": 1},
                {"type": "animation", "animation": 1},
            ]},
            {"type": "photo", "photo": 0},
        ]))
        .unwrap();
        let mut refs = Refs {
            media: &media,
            ..Refs::default()
        };
        let out = blocks_tl(&arg, &mut refs).unwrap();
        assert_eq!((refs.photos.len(), refs.documents.len()), (1, 1));
        let tl::enums::PageBlock::Collage(collage) = &out[0] else {
            panic!("a collage");
        };
        assert!(
            matches!(&collage.items[0], tl::enums::PageBlock::Photo(p) if p.photo_id == 1 && p.spoiler)
        );
        assert!(
            matches!(&collage.items[1], tl::enums::PageBlock::Video(v) if v.video_id == 3 && !v.autoplay)
        );
        assert!(
            matches!(&collage.items[2], tl::enums::PageBlock::Video(v) if v.autoplay && v.r#loop)
        );
        // a photo block can't hold a document
        let arg: Vec<RichBlockArg> =
            serde_json::from_value(json!([{"type": "photo", "photo": 1}])).unwrap();
        assert!(blocks_tl(&arg, &mut refs).is_err());
    }
}
