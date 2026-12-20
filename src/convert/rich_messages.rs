//! Rich messages (past Pyrogram 2.0.106): structured messages built from
//! blocks and rich text, which bots stream AI replies with. The server
//! sends them as Instant View's `PageBlock` and `RichText` trees; this
//! module turns them into the Bot API's `RichMessage`, `RichBlock*` and
//! `RichText*` (as TDLib and telegram-bot-api do), and the rich texts a
//! quote of one keeps.

use std::collections::HashMap;

use grammers_tl_types as tl;
use serde_json::{Map, Value, json};

use super::*;

/// What a rich message's blocks refer to: its users, photos and
/// documents by id, and the anchors (`true` for references, which have
/// text) its links may point at.
struct RichCtx<'a> {
    users: &'a [tl::enums::User],
    photos: HashMap<i64, &'a tl::types::Photo>,
    documents: HashMap<i64, &'a tl::enums::Document>,
    anchors: HashMap<String, bool>,
}

impl<'a> RichCtx<'a> {
    fn new(users: &'a [tl::enums::User]) -> Self {
        Self {
            users,
            photos: HashMap::new(),
            documents: HashMap::new(),
            anchors: HashMap::new(),
        }
    }
}

/// A raw `richMessage` as schema `rich_message`: its `blocks` (the
/// Bot API's `RichBlock*`) and `is_rtl`. Blocks the Bot API has no type
/// for (Instant View's titles, embeds, related articles, ...) and media
/// blocks whose file is missing are left out. Links to `#name` become
/// anchor or reference links when the message defines that name.
pub(crate) fn rich_message_json(
    message: &tl::enums::RichMessage,
    users: &[tl::enums::User],
) -> Value {
    let tl::enums::RichMessage::Message(message) = message;
    let mut ctx = RichCtx::new(users);
    for photo in &message.photos {
        if let tl::enums::Photo::Photo(photo) = photo {
            ctx.photos.insert(photo.id, photo);
        }
    }
    for document in &message.documents {
        if let tl::enums::Document::Document(doc) = document {
            ctx.documents.insert(doc.id, document);
        }
    }
    let mut blocks = Value::Array(blocks_json(&mut ctx, &message.blocks));
    resolve_anchor_links(&mut blocks, &ctx.anchors);
    json!({
        "blocks": blocks,
        "is_rtl": message.rtl.then_some(true),
    })
}

/// The rich texts of a quote from a rich message (`quote_rich`), as
/// schema rich texts.
pub(crate) fn rich_texts_json(texts: &[tl::enums::RichText], users: &[tl::enums::User]) -> Value {
    let mut ctx = RichCtx::new(users);
    let mut value = Value::Array(
        texts
            .iter()
            .map(|text| rich_text_json(&mut ctx, text))
            .collect(),
    );
    resolve_anchor_links(&mut value, &ctx.anchors);
    value
}

/// Whether a rich text shows nothing.
fn is_empty(text: &tl::enums::RichText) -> bool {
    match text {
        tl::enums::RichText::TextEmpty => true,
        tl::enums::RichText::TextPlain(t) => t.text.is_empty(),
        _ => false,
    }
}

/// The plain text a rich text shows.
fn full_text(text: &tl::enums::RichText) -> String {
    use tl::enums::RichText as R;
    match text {
        R::TextEmpty | R::TextImage(_) | R::TextMath(_) => String::new(),
        R::TextPlain(t) => t.text.clone(),
        R::TextCustomEmoji(t) => t.alt.clone(),
        R::TextConcat(t) => t.texts.iter().map(full_text).collect(),
        R::TextBold(t) => full_text(&t.text),
        R::TextItalic(t) => full_text(&t.text),
        R::TextUnderline(t) => full_text(&t.text),
        R::TextStrike(t) => full_text(&t.text),
        R::TextFixed(t) => full_text(&t.text),
        R::TextUrl(t) => full_text(&t.text),
        R::TextEmail(t) => full_text(&t.text),
        R::TextSubscript(t) => full_text(&t.text),
        R::TextSuperscript(t) => full_text(&t.text),
        R::TextMarked(t) => full_text(&t.text),
        R::TextPhone(t) => full_text(&t.text),
        R::TextAnchor(t) => full_text(&t.text),
        R::TextSpoiler(t) => full_text(&t.text),
        R::TextMention(t) => full_text(&t.text),
        R::TextHashtag(t) => full_text(&t.text),
        R::TextBotCommand(t) => full_text(&t.text),
        R::TextCashtag(t) => full_text(&t.text),
        R::TextAutoUrl(t) => full_text(&t.text),
        R::TextAutoEmail(t) => full_text(&t.text),
        R::TextAutoPhone(t) => full_text(&t.text),
        R::TextBankCard(t) => full_text(&t.text),
        R::TextMentionName(t) => full_text(&t.text),
        R::TextDate(t) => full_text(&t.text),
        R::TextDiff(t) => full_text(&t.text),
        R::TextButton(t) => full_text(&t.text),
        R::TextTonAddress(t) => full_text(&t.text),
    }
}

/// `text` without its first character when that is `prefix`.
fn trim_first(text: String, prefix: char) -> String {
    match text.strip_prefix(prefix) {
        Some(rest) => rest.to_string(),
        None => text,
    }
}

/// A rich text wrapped in a styling kind: `{"type": kind, "text": ...}`.
fn styled(ctx: &mut RichCtx<'_>, kind: &str, text: &tl::enums::RichText) -> Value {
    json!({"type": kind, "text": rich_text_json(ctx, text)})
}

/// A rich text wrapped in a kind with one more field.
fn styled_with(
    ctx: &mut RichCtx<'_>,
    kind: &str,
    text: &tl::enums::RichText,
    key: &str,
    value: Value,
) -> Value {
    let mut value_map = json!({"type": kind, "text": rich_text_json(ctx, text)});
    value_map[key] = value;
    value_map
}

/// A raw rich text as the Bot API's `RichText`: a string for plain text, a
/// list for a concatenation, otherwise an object tagged by `type`.
fn rich_text_json(ctx: &mut RichCtx<'_>, text: &tl::enums::RichText) -> Value {
    use tl::enums::RichText as R;
    match text {
        // icons and diffs have no Bot API type: they show as nothing
        R::TextEmpty | R::TextImage(_) | R::TextDiff(_) => json!(""),
        R::TextPlain(t) => json!(t.text),
        R::TextConcat(t) => Value::Array(t.texts.iter().map(|t| rich_text_json(ctx, t)).collect()),
        R::TextBold(t) => styled(ctx, "bold", &t.text),
        R::TextItalic(t) => styled(ctx, "italic", &t.text),
        R::TextUnderline(t) => styled(ctx, "underline", &t.text),
        R::TextStrike(t) => styled(ctx, "strikethrough", &t.text),
        R::TextFixed(t) => styled(ctx, "code", &t.text),
        R::TextSubscript(t) => styled(ctx, "subscript", &t.text),
        R::TextSuperscript(t) => styled(ctx, "superscript", &t.text),
        R::TextMarked(t) => styled(ctx, "marked", &t.text),
        R::TextSpoiler(t) => styled(ctx, "spoiler", &t.text),
        R::TextUrl(t) => styled_with(ctx, "url", &t.text, "url", json!(t.url)),
        R::TextEmail(t) => styled_with(
            ctx,
            "email_address",
            &t.text,
            "email_address",
            json!(t.email),
        ),
        R::TextPhone(t) => {
            styled_with(ctx, "phone_number", &t.text, "phone_number", json!(t.phone))
        }
        R::TextAutoUrl(t) => {
            let url = full_text(&t.text);
            styled_with(ctx, "url", &t.text, "url", json!(url))
        }
        R::TextAutoEmail(t) => {
            let email = full_text(&t.text);
            styled_with(ctx, "email_address", &t.text, "email_address", json!(email))
        }
        R::TextAutoPhone(t) => {
            let phone = full_text(&t.text);
            styled_with(ctx, "phone_number", &t.text, "phone_number", json!(phone))
        }
        R::TextBankCard(t) => {
            let number = full_text(&t.text);
            styled_with(
                ctx,
                "bank_card_number",
                &t.text,
                "bank_card_number",
                json!(number),
            )
        }
        R::TextTonAddress(t) => {
            let address = full_text(&t.text);
            styled_with(ctx, "ton_address", &t.text, "address", json!(address))
        }
        R::TextMention(t) => {
            let username = trim_first(full_text(&t.text), '@');
            styled_with(ctx, "mention", &t.text, "username", json!(username))
        }
        R::TextHashtag(t) => {
            let hashtag = trim_first(full_text(&t.text), '#');
            styled_with(ctx, "hashtag", &t.text, "hashtag", json!(hashtag))
        }
        R::TextCashtag(t) => {
            let cashtag = trim_first(full_text(&t.text), '$');
            styled_with(ctx, "cashtag", &t.text, "cashtag", json!(cashtag))
        }
        R::TextBotCommand(t) => {
            let command = trim_first(full_text(&t.text), '/');
            styled_with(ctx, "bot_command", &t.text, "bot_command", json!(command))
        }
        R::TextMentionName(t) => {
            let user = user_or_stub(ctx.users, t.user_id);
            styled_with(ctx, "text_mention", &t.text, "user", user)
        }
        R::TextDate(t) => {
            let format = date_time_format_flags(
                t.relative,
                t.day_of_week,
                t.short_date,
                t.long_date,
                t.short_time,
                t.long_time,
            );
            let mut value = styled(ctx, "date_time", &t.text);
            value["unix_time"] = json!(t.date);
            value["date_time_format"] = json!(format);
            value
        }
        R::TextMath(t) => json!({"type": "mathematical_expression", "expression": t.source}),
        R::TextCustomEmoji(t) => json!({
            "type": "custom_emoji",
            "custom_emoji_id": t.document_id.to_string(),
            "alternative_text": t.alt,
        }),
        // An anchor with text is a reference (a footnote) links may point at.
        R::TextAnchor(t) => {
            let reference = !is_empty(&t.text);
            ctx.anchors.insert(t.name.clone(), reference);
            if reference {
                styled_with(ctx, "reference", &t.text, "name", json!(t.name))
            } else {
                json!({"type": "anchor", "name": t.name})
            }
        }
        R::TextButton(t) => {
            json!({"type": "button", "button": button_json(ctx, &t.text, &t.r#type, t.style.as_ref())})
        }
    }
}

/// A button in a rich message as the Bot API's `RichMessageButton`: its
/// rich `text`, its `style` and what it does, with the field names of an
/// inline keyboard button.
fn button_json(
    ctx: &mut RichCtx<'_>,
    text: &tl::enums::RichText,
    r#type: &tl::enums::InlineButtonType,
    style: Option<&tl::enums::RichButtonStyle>,
) -> Value {
    let button = tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
        style: None,
        text: String::new(),
        r#type: r#type.clone(),
    });
    let mut value = inline_button_json(&button);
    value["text"] = rich_text_json(ctx, text);
    if let Some(tl::enums::RichButtonStyle::Style(style)) = style {
        let name = if style.bg_primary {
            Some("primary")
        } else if style.bg_danger {
            Some("danger")
        } else if style.bg_success {
            Some("success")
        } else if style.link {
            Some("link")
        } else {
            None
        };
        if let Some(name) = name {
            value["style"] = json!(name);
        }
    }
    value
}

/// A block caption as the Bot API's `RichBlockCaption`; null when it shows
/// nothing.
fn caption_json(ctx: &mut RichCtx<'_>, caption: &tl::enums::PageCaption) -> Value {
    let tl::enums::PageCaption::Caption(caption) = caption;
    if is_empty(&caption.text) && is_empty(&caption.credit) {
        return Value::Null;
    }
    json!({
        "text": rich_text_json(ctx, &caption.text),
        "credit": optional_text(ctx, &caption.credit),
    })
}

/// A rich text that may be left out: null when it shows nothing.
fn optional_text(ctx: &mut RichCtx<'_>, text: &tl::enums::RichText) -> Value {
    if is_empty(text) {
        Value::Null
    } else {
        rich_text_json(ctx, text)
    }
}

fn blocks_json(ctx: &mut RichCtx<'_>, blocks: &[tl::enums::PageBlock]) -> Vec<Value> {
    blocks
        .iter()
        .filter_map(|block| block_json(ctx, block))
        .collect()
}

/// A block with a single rich text, such as a paragraph.
fn text_block(ctx: &mut RichCtx<'_>, kind: &str, text: &tl::enums::RichText) -> Value {
    json!({"type": kind, "text": rich_text_json(ctx, text)})
}

/// A list item as the Bot API's `RichBlockListItem`; an item with no
/// blocks gets an empty paragraph, as TDLib gives it.
fn list_item_json(
    label: String,
    mut blocks: Vec<Value>,
    checkbox: bool,
    checked: bool,
    ordered: Option<(i32, String)>,
) -> Value {
    if blocks.is_empty() {
        blocks.push(json!({"type": "paragraph", "text": ""}));
    }
    let (value, kind) = match ordered {
        Some((value, kind)) => (json!(value), json!(kind)),
        None => (Value::Null, Value::Null),
    };
    json!({
        "label": label,
        "blocks": blocks,
        "has_checkbox": checkbox.then_some(true),
        "is_checked": (checkbox && checked).then_some(true),
        "value": value,
        "type": kind,
    })
}

/// An ordered list's label type, `"1"` unless one of `a`, `A`, `i`, `I`.
fn list_type(kind: Option<&str>) -> String {
    match kind {
        Some(kind @ ("a" | "A" | "i" | "I" | "1")) => kind.to_string(),
        _ => "1".to_string(),
    }
}

/// The label of the item numbered `num` in an ordered list of `kind`, as
/// TDLib makes it: letters, Roman numerals or digits, and a period.
pub(crate) fn ordered_list_label(num: i32, kind: &str) -> String {
    if matches!(kind, "a" | "A") && num > 0 {
        let mut letters = Vec::new();
        let mut n = num;
        while n > 0 {
            n -= 1;
            letters.push((b'A' + (n % 26) as u8) as char);
            n /= 26;
        }
        let label: String = letters.into_iter().rev().collect();
        let label = if kind == "a" {
            label.to_lowercase()
        } else {
            label
        };
        return format!("{label}.");
    }
    if matches!(kind, "i" | "I") && num > 0 && num < 4000 {
        const NUMERALS: [(i32, &str); 13] = [
            (1000, "M"),
            (900, "CM"),
            (500, "D"),
            (400, "CD"),
            (100, "C"),
            (90, "XC"),
            (50, "L"),
            (40, "XL"),
            (10, "X"),
            (9, "IX"),
            (5, "V"),
            (4, "IV"),
            (1, "I"),
        ];
        let mut label = String::new();
        let mut n = num;
        for (value, numeral) in NUMERALS {
            while n >= value {
                label.push_str(numeral);
                n -= value;
            }
        }
        let label = if kind == "i" {
            label.to_lowercase()
        } else {
            label
        };
        return format!("{label}.");
    }
    format!("{num}.")
}

/// A media block whose document is of `kind`: `{"type": block, key: object}`,
/// or `None` when the document is missing or of another kind.
fn document_block(
    ctx: &RichCtx<'_>,
    id: i64,
    accept: impl Fn(&str) -> Option<&'static str>,
) -> Option<(&'static str, Value)> {
    let document = ctx.documents.get(&id)?;
    let tl::enums::Document::Document(doc) = document else {
        return None;
    };
    let media = tl::types::MessageMediaDocument {
        nopremium: false,
        spoiler: false,
        video: false,
        round: false,
        voice: false,
        document: Some(tl::enums::Document::Document(doc.clone())),
        alt_documents: None,
        video_cover: None,
        video_timestamp: None,
        ttl_seconds: None,
    };
    let (kind, value) = document_media_json(&media)?;
    accept(kind).map(|block| (block, value))
}

/// A media block: its `type`, the media under the type's own key, its
/// spoiler flag and caption.
fn media_block(
    ctx: &mut RichCtx<'_>,
    (kind, media): (&str, Value),
    spoiler: bool,
    caption: &tl::enums::PageCaption,
) -> Value {
    let mut map = Map::new();
    map.insert("type".into(), json!(kind));
    map.insert(kind.into(), media);
    if spoiler {
        map.insert("has_spoiler".into(), json!(true));
    }
    map.insert("caption".into(), caption_json(ctx, caption));
    Value::Object(map)
}

/// A raw block as the Bot API's `RichBlock`; `None` for kinds it has no
/// type for and media blocks whose file is missing.
fn block_json(ctx: &mut RichCtx<'_>, block: &tl::enums::PageBlock) -> Option<Value> {
    use tl::enums::PageBlock as B;
    Some(match block {
        B::Paragraph(b) => text_block(ctx, "paragraph", &b.text),
        B::Heading1(b) => heading(ctx, &b.text, 1),
        B::Heading2(b) => heading(ctx, &b.text, 2),
        B::Heading3(b) => heading(ctx, &b.text, 3),
        B::Heading4(b) => heading(ctx, &b.text, 4),
        B::Heading5(b) => heading(ctx, &b.text, 5),
        B::Heading6(b) => heading(ctx, &b.text, 6),
        B::Preformatted(b) => {
            let mut value = text_block(ctx, "pre", &b.text);
            if !b.language.is_empty() {
                value["language"] = json!(b.language);
            }
            value
        }
        B::Footer(b) => text_block(ctx, "footer", &b.text),
        B::Divider => json!({"type": "divider"}),
        B::Math(b) => json!({"type": "mathematical_expression", "expression": b.source}),
        B::Anchor(b) => {
            ctx.anchors.entry(b.name.clone()).or_insert(false);
            json!({"type": "anchor", "name": b.name})
        }
        B::Thinking(b) => text_block(ctx, "thinking", &b.text),
        B::List(b) => {
            let items: Vec<Value> = b
                .items
                .iter()
                .map(|item| {
                    let (checkbox, checked, blocks) = match item {
                        tl::enums::PageListItem::Text(i) => (
                            i.checkbox,
                            i.checked,
                            vec![text_block(ctx, "paragraph", &i.text)],
                        ),
                        tl::enums::PageListItem::Blocks(i) => {
                            (i.checkbox, i.checked, blocks_json(ctx, &i.blocks))
                        }
                    };
                    list_item_json("\u{2022}".into(), blocks, checkbox, checked, None)
                })
                .collect();
            json!({"type": "list", "items": items})
        }
        B::OrderedList(b) => {
            let base = list_type(b.r#type.as_deref());
            let mut next = b.start.unwrap_or(1);
            let mut items = Vec::with_capacity(b.items.len());
            for item in &b.items {
                let (checkbox, checked, num, value, kind, blocks) = match item {
                    tl::enums::PageListOrderedItem::Text(i) => (
                        i.checkbox,
                        i.checked,
                        i.num.clone(),
                        i.value,
                        i.r#type.clone(),
                        vec![text_block(ctx, "paragraph", &i.text)],
                    ),
                    tl::enums::PageListOrderedItem::Blocks(i) => (
                        i.checkbox,
                        i.checked,
                        i.num.clone(),
                        i.value,
                        i.r#type.clone(),
                        blocks_json(ctx, &i.blocks),
                    ),
                };
                let value = value.unwrap_or(next);
                let kind = match kind.as_deref() {
                    None | Some("") => base.clone(),
                    kind => list_type(kind),
                };
                let label = match num {
                    Some(num) if !num.is_empty() => format!("{num}."),
                    _ => ordered_list_label(value, &kind),
                };
                next = if b.reversed { value - 1 } else { value + 1 };
                items.push(list_item_json(
                    label,
                    blocks,
                    checkbox,
                    checked,
                    Some((value, kind)),
                ));
            }
            json!({"type": "list", "items": items})
        }
        B::Blockquote(b) => json!({
            "type": if b.collapsed { "expandable_blockquote" } else { "blockquote" },
            "blocks": [text_block(ctx, "paragraph", &b.text)],
            "credit": optional_text(ctx, &b.caption),
        }),
        B::BlockquoteBlocks(b) => json!({
            "type": if b.collapsed { "expandable_blockquote" } else { "blockquote" },
            "blocks": blocks_json(ctx, &b.blocks),
            "credit": optional_text(ctx, &b.caption),
        }),
        B::Pullquote(b) => json!({
            "type": "pullquote",
            "text": rich_text_json(ctx, &b.text),
            "credit": optional_text(ctx, &b.caption),
        }),
        B::Collage(b) => json!({
            "type": "collage",
            "blocks": blocks_json(ctx, &b.items),
            "caption": caption_json(ctx, &b.caption),
        }),
        B::Slideshow(b) => json!({
            "type": "slideshow",
            "blocks": blocks_json(ctx, &b.items),
            "caption": caption_json(ctx, &b.caption),
        }),
        B::Table(b) => {
            let cells: Vec<Vec<Value>> = b
                .rows
                .iter()
                .map(|tl::enums::PageTableRow::Row(row)| {
                    row.cells
                        .iter()
                        .map(|cell| table_cell_json(ctx, cell))
                        .collect()
                })
                .collect();
            json!({
                "type": "table",
                "cells": cells,
                "is_bordered": b.bordered.then_some(true),
                "is_striped": b.striped.then_some(true),
                "is_compact": b.compact.then_some(true),
                "caption": optional_text(ctx, &b.title),
            })
        }
        B::Details(b) => json!({
            "type": "details",
            "summary": rich_text_json(ctx, &b.title),
            "blocks": blocks_json(ctx, &b.blocks),
            "is_open": b.open.then_some(true),
        }),
        B::Map(b) => {
            let location = location_media_json(&b.geo);
            if location.is_null() {
                return None;
            }
            json!({
                "type": "map",
                "location": location,
                "zoom": b.zoom,
                "width": b.w,
                "height": b.h,
                "caption": caption_json(ctx, &b.caption),
            })
        }
        B::ButtonRow(b) => {
            let buttons: Vec<Value> = b
                .buttons
                .iter()
                .map(|tl::enums::PageButton::Button(button)| {
                    button_json(ctx, &button.text, &button.r#type, button.style.as_ref())
                })
                .collect();
            let align = if b.align_left {
                Some("left")
            } else if b.align_center {
                Some("center")
            } else if b.align_right {
                Some("right")
            } else {
                None
            };
            json!({"type": "buttons", "buttons": buttons, "align": align})
        }
        B::Photo(b) => {
            let photo = ctx
                .photos
                .get(&b.photo_id)
                .and_then(|photo| photo_json_from_photo(photo, None))?;
            media_block(ctx, ("photo", photo), b.spoiler, &b.caption)
        }
        // a video block holds an animation or a video
        B::Video(b) => {
            let media = document_block(ctx, b.video_id, |kind| match kind {
                MEDIA_KIND_ANIMATION => Some("animation"),
                MEDIA_KIND_VIDEO => Some("video"),
                _ => None,
            })?;
            media_block(ctx, media, b.spoiler, &b.caption)
        }
        // an audio block holds a voice note or a music file
        B::Audio(b) => {
            let media = document_block(ctx, b.audio_id, |kind| match kind {
                MEDIA_KIND_VOICE => Some("voice_note"),
                MEDIA_KIND_AUDIO => Some("audio"),
                _ => None,
            })?;
            media_block(ctx, media, false, &b.caption)
        }
        B::Document(b) => {
            let media = document_block(ctx, b.document_id, |_| Some("document"))?;
            media_block(ctx, media, false, &b.caption)
        }
        // Instant View's own blocks: no Bot API type
        B::Unsupported
        | B::Title(_)
        | B::Subtitle(_)
        | B::AuthorDate(_)
        | B::Header(_)
        | B::Subheader(_)
        | B::Kicker(_)
        | B::Cover(_)
        | B::Embed(_)
        | B::EmbedPost(_)
        | B::Channel(_)
        | B::RelatedArticles(_)
        | B::InputPageBlockMap(_) => return None,
    })
}

fn heading(ctx: &mut RichCtx<'_>, text: &tl::enums::RichText, size: i32) -> Value {
    let mut value = text_block(ctx, "heading", text);
    value["size"] = json!(size);
    value
}

/// A table cell as the Bot API's `RichBlockTableCell`.
fn table_cell_json(ctx: &mut RichCtx<'_>, cell: &tl::enums::PageTableCell) -> Value {
    let tl::enums::PageTableCell::Cell(cell) = cell;
    let align = if cell.align_center {
        "center"
    } else if cell.align_right {
        "right"
    } else {
        "left"
    };
    let valign = if cell.valign_middle {
        "middle"
    } else if cell.valign_bottom {
        "bottom"
    } else {
        "top"
    };
    json!({
        "text": cell.text.as_ref().filter(|text| !is_empty(text)).map(|text| rich_text_json(ctx, text)),
        "is_header": cell.header.then_some(true),
        "colspan": cell.colspan.filter(|&span| span > 1),
        "rowspan": cell.rowspan.filter(|&span| span > 1),
        "align": align,
        "valign": valign,
    })
}

/// Decode `%XX` escapes; `None` when the result isn't UTF-8.
fn percent_decode(text: &str) -> Option<String> {
    let bytes = text.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%'
            && let Some(Ok(byte)) = text
                .get(i + 1..i + 3)
                .map(|hex| u8::from_str_radix(hex, 16))
        {
            out.push(byte);
            i += 3;
        } else {
            out.push(bytes[i]);
            i += 1;
        }
    }
    String::from_utf8(out).ok()
}

/// Turn every `url` rich text linking to `#name` into an `anchor_link` (or a
/// `reference_link`, for a reference) when the message defines `name`, as
/// TDLib does; `#` alone links back to the top.
fn resolve_anchor_links(value: &mut Value, anchors: &HashMap<String, bool>) {
    match value {
        Value::Array(items) => {
            for item in items {
                resolve_anchor_links(item, anchors);
            }
        }
        Value::Object(map) => {
            for item in map.values_mut() {
                resolve_anchor_links(item, anchors);
            }
            if map.get("type").and_then(Value::as_str) != Some("url") {
                return;
            }
            let Some(name) = map
                .get("url")
                .and_then(Value::as_str)
                .and_then(|url| url.strip_prefix('#'))
            else {
                return;
            };
            let found = [Some(name.to_string()), percent_decode(name)]
                .into_iter()
                .flatten()
                .find_map(|name| {
                    if name.is_empty() {
                        return Some((name, false));
                    }
                    anchors.get(&name).map(|&reference| (name, reference))
                });
            if let Some((name, reference)) = found {
                map.remove("url");
                if reference {
                    map.insert("type".into(), json!("reference_link"));
                    map.insert("reference_name".into(), json!(name));
                } else {
                    map.insert("type".into(), json!("anchor_link"));
                    map.insert("anchor_name".into(), json!(name));
                }
            }
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn plain(text: &str) -> tl::enums::RichText {
        tl::enums::RichText::TextPlain(tl::types::TextPlain {
            text: text.to_string(),
        })
    }

    fn caption(text: &str) -> tl::enums::PageCaption {
        tl::enums::PageCaption::Caption(tl::types::PageCaption {
            text: plain(text),
            credit: tl::enums::RichText::TextEmpty,
        })
    }

    fn message(blocks: Vec<tl::enums::PageBlock>) -> tl::enums::RichMessage {
        tl::enums::RichMessage::Message(tl::types::RichMessage {
            rtl: true,
            part: false,
            blocks,
            photos: vec![],
            documents: vec![],
        })
    }

    #[test]
    fn texts_take_the_bot_api_shapes() {
        use tl::enums::RichText as R;
        let text = R::TextConcat(tl::types::TextConcat {
            texts: vec![
                plain("Hi "),
                R::TextBold(Box::new(tl::types::TextBold {
                    text: R::TextFixed(Box::new(tl::types::TextFixed { text: plain("x") })),
                })),
                R::TextMention(Box::new(tl::types::TextMention {
                    text: plain("@durov"),
                })),
                R::TextDate(Box::new(tl::types::TextDate {
                    relative: false,
                    short_time: true,
                    long_time: false,
                    short_date: false,
                    long_date: true,
                    day_of_week: true,
                    text: plain("then"),
                    date: 1_700_000_000,
                })),
                R::TextCustomEmoji(tl::types::TextCustomEmoji {
                    document_id: 77,
                    alt: "🙂".into(),
                }),
                R::TextAutoUrl(Box::new(tl::types::TextAutoUrl {
                    text: plain("t.me"),
                })),
                R::TextMentionName(Box::new(tl::types::TextMentionName {
                    text: plain("you"),
                    user_id: 5,
                })),
            ],
        });
        let value = rich_texts_json(&[text], &[]);
        assert_eq!(
            value,
            json!([[
                "Hi ",
                {"type": "bold", "text": {"type": "code", "text": "x"}},
                {"type": "mention", "text": "@durov", "username": "durov"},
                {"type": "date_time", "text": "then", "unix_time": 1_700_000_000, "date_time_format": "wDt"},
                {"type": "custom_emoji", "custom_emoji_id": "77", "alternative_text": "🙂"},
                {"type": "url", "text": "t.me", "url": "t.me"},
                {"type": "text_mention", "text": "you", "user": {"v": 1, "id": 5}},
            ]])
        );
    }

    #[test]
    fn blocks_lists_and_anchor_links() {
        use tl::enums::PageBlock as B;
        use tl::enums::RichText as R;
        let link = |url: &str| {
            R::TextUrl(Box::new(tl::types::TextUrl {
                text: plain("see"),
                url: url.into(),
                webpage_id: 0,
            }))
        };
        let blocks = vec![
            B::Heading2(tl::types::PageBlockHeading2 {
                text: plain("Title"),
            }),
            B::Anchor(tl::types::PageBlockAnchor { name: "top".into() }),
            B::Paragraph(tl::types::PageBlockParagraph {
                text: R::TextConcat(tl::types::TextConcat {
                    texts: vec![
                        link("#top"),
                        link("#note"),
                        link("#"),
                        link("#missing"),
                        R::TextAnchor(Box::new(tl::types::TextAnchor {
                            text: plain("1"),
                            name: "note".into(),
                        })),
                    ],
                }),
            }),
            B::OrderedList(tl::types::PageBlockOrderedList {
                reversed: false,
                items: vec![
                    tl::enums::PageListOrderedItem::Text(tl::types::PageListOrderedItemText {
                        checkbox: true,
                        checked: true,
                        num: None,
                        text: plain("a"),
                        value: None,
                        r#type: None,
                    }),
                    tl::enums::PageListOrderedItem::Blocks(tl::types::PageListOrderedItemBlocks {
                        checkbox: false,
                        checked: false,
                        num: None,
                        blocks: vec![],
                        value: None,
                        r#type: None,
                    }),
                ],
                start: Some(3),
                r#type: Some("I".into()),
            }),
            B::Blockquote(tl::types::PageBlockBlockquote {
                collapsed: true,
                text: plain("q"),
                caption: R::TextEmpty,
            }),
            // no Bot API type, and a photo the message doesn't carry
            B::Title(tl::types::PageBlockTitle { text: plain("x") }),
            B::Photo(tl::types::PageBlockPhoto {
                spoiler: false,
                photo_id: 9,
                caption: caption(""),
                url: None,
                webpage_id: None,
            }),
            B::Divider,
        ];
        let value = rich_message_json(&message(blocks), &[]);
        assert_eq!(value["is_rtl"], json!(true));
        let blocks = value["blocks"].as_array().unwrap();
        assert_eq!(blocks.len(), 6);
        assert_eq!(
            blocks[0],
            json!({"type": "heading", "text": "Title", "size": 2})
        );
        assert_eq!(
            blocks[2]["text"],
            json!([
                {"type": "anchor_link", "text": "see", "anchor_name": "top"},
                {"type": "reference_link", "text": "see", "reference_name": "note"},
                {"type": "anchor_link", "text": "see", "anchor_name": ""},
                {"type": "url", "text": "see", "url": "#missing"},
                {"type": "reference", "text": "1", "name": "note"},
            ])
        );
        let items = blocks[3]["items"].as_array().unwrap();
        assert_eq!(items[0]["label"], "III.");
        assert_eq!(items[0]["value"], 3);
        assert_eq!(items[0]["type"], "I");
        assert_eq!(items[0]["is_checked"], true);
        assert_eq!(items[1]["label"], "IV.");
        assert_eq!(
            items[1]["blocks"],
            json!([{"type": "paragraph", "text": ""}])
        );
        assert_eq!(
            blocks[4],
            json!({
                "type": "expandable_blockquote",
                "blocks": [{"type": "paragraph", "text": "q"}],
                "credit": null,
            })
        );
        assert_eq!(blocks[5], json!({"type": "divider"}));
    }

    #[test]
    fn messages_keep_their_text_and_carry_the_rich_message() {
        let raw = tl::types::Message {
            rich_message: Some(message(vec![tl::enums::PageBlock::Paragraph(
                tl::types::PageBlockParagraph {
                    text: plain("Hello"),
                },
            )])),
            reply_to: Some(tl::enums::MessageReplyHeader::Header(
                tl::types::MessageReplyHeader {
                    reply_to_scheduled: false,
                    forum_topic: false,
                    quote: true,
                    reply_to_ephemeral: false,
                    reply_to_msg_id: Some(4),
                    reply_to_peer_id: None,
                    reply_from: None,
                    reply_media: None,
                    reply_to_top_id: None,
                    quote_text: None,
                    quote_entities: None,
                    quote_offset: Some(2),
                    todo_item_id: None,
                    poll_option: None,
                    quote_rich: Some(vec![plain("llo")]),
                },
            )),
            ..bare_message(7, 42, "Hello", false)
        };
        let value = raw_message_json(&tl::enums::Message::Message(raw), &[], &[]);
        assert_eq!(value["text"], "Hello");
        assert_eq!(
            value["rich_message"],
            json!({"blocks": [{"type": "paragraph", "text": "Hello"}], "is_rtl": true})
        );
        assert_eq!(value["quote"]["text"], "");
        assert_eq!(value["quote"]["rich_texts"], json!(["llo"]));
        assert_eq!(value["quote"]["position"], 2);
    }

    #[test]
    fn buttons_tables_and_labels() {
        let button = tl::enums::PageButton::Button(tl::types::PageButton {
            text: plain("Go"),
            r#type: tl::enums::InlineButtonType::Callback(tl::types::InlineButtonTypeCallback {
                requires_password: false,
                data: b"go".to_vec(),
            }),
            style: Some(tl::enums::RichButtonStyle::Style(
                tl::types::RichButtonStyle {
                    bg_primary: false,
                    bg_danger: false,
                    bg_success: false,
                    link: true,
                },
            )),
        });
        let blocks = vec![
            tl::enums::PageBlock::ButtonRow(tl::types::PageBlockButtonRow {
                align_left: false,
                align_center: true,
                align_right: false,
                buttons: vec![button],
            }),
            tl::enums::PageBlock::Table(tl::types::PageBlockTable {
                bordered: true,
                striped: false,
                compact: false,
                title: tl::enums::RichText::TextEmpty,
                rows: vec![tl::enums::PageTableRow::Row(tl::types::PageTableRow {
                    cells: vec![tl::enums::PageTableCell::Cell(tl::types::PageTableCell {
                        header: true,
                        align_center: false,
                        align_right: true,
                        valign_middle: false,
                        valign_bottom: false,
                        text: Some(plain("h")),
                        colspan: Some(2),
                        rowspan: Some(1),
                    })],
                })],
            }),
        ];
        let value = rich_message_json(&message(blocks), &[]);
        assert_eq!(
            value["blocks"][0],
            json!({
                "type": "buttons",
                "buttons": [{"text": "Go", "callback_data": "go", "style": "link"}],
                "align": "center",
            })
        );
        assert_eq!(
            value["blocks"][1]["cells"],
            json!([[{
                "text": "h", "is_header": true, "colspan": 2, "rowspan": null,
                "align": "right", "valign": "top",
            }]])
        );
        assert_eq!(ordered_list_label(28, "a"), "ab.");
        assert_eq!(ordered_list_label(1994, "i"), "mcmxciv.");
        assert_eq!(ordered_list_label(0, "I"), "0.");
        assert_eq!(percent_decode("caf%C3%A9").as_deref(), Some("café"));
    }
}
