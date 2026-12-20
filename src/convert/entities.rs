//! Message entities as schema JSON.

use grammers_tl_types as tl;
use serde_json::{Value, json};

/// A date entity's flags as the Bot API's `date_time_format`
/// (`r|w?[dD]?[tT]?`).
pub(crate) fn date_time_format(entity: &tl::types::MessageEntityFormattedDate) -> String {
    date_time_format_flags(
        entity.relative,
        entity.day_of_week,
        entity.short_date,
        entity.long_date,
        entity.short_time,
        entity.long_time,
    )
}

/// A date's display flags (an entity's, or a rich text's) as the Bot API's
/// `date_time_format`.
pub(crate) fn date_time_format_flags(
    relative: bool,
    day_of_week: bool,
    short_date: bool,
    long_date: bool,
    short_time: bool,
    long_time: bool,
) -> String {
    if relative {
        return "r".into();
    }
    let mut format = String::new();
    for (set, code) in [
        (day_of_week, 'w'),
        (short_date, 'd'),
        (long_date, 'D'),
        (short_time, 't'),
        (long_time, 'T'),
    ] {
        if set {
            format.push(code);
        }
    }
    format
}

/// A raw TL entity list as schema `entities` (Pyrogram's
/// `MessageEntityType` values), or `None` when the message has none.
pub(crate) fn entities_value(entities: Option<&[tl::enums::MessageEntity]>) -> Value {
    let Some(entities) = entities else {
        return Value::Null;
    };
    let list: Vec<Value> = entities
        .iter()
        .filter_map(|entity| {
            let (ty, offset, length) = match entity {
                tl::enums::MessageEntity::Mention(e) => ("mention", e.offset, e.length),
                tl::enums::MessageEntity::Hashtag(e) => ("hashtag", e.offset, e.length),
                tl::enums::MessageEntity::Cashtag(e) => ("cashtag", e.offset, e.length),
                tl::enums::MessageEntity::BotCommand(e) => ("bot_command", e.offset, e.length),
                tl::enums::MessageEntity::Url(e) => ("url", e.offset, e.length),
                tl::enums::MessageEntity::Email(e) => ("email", e.offset, e.length),
                tl::enums::MessageEntity::Phone(e) => ("phone_number", e.offset, e.length),
                tl::enums::MessageEntity::Bold(e) => ("bold", e.offset, e.length),
                tl::enums::MessageEntity::Italic(e) => ("italic", e.offset, e.length),
                tl::enums::MessageEntity::Underline(e) => ("underline", e.offset, e.length),
                tl::enums::MessageEntity::Strike(e) => ("strikethrough", e.offset, e.length),
                tl::enums::MessageEntity::Spoiler(e) => ("spoiler", e.offset, e.length),
                tl::enums::MessageEntity::Code(e) => ("code", e.offset, e.length),
                tl::enums::MessageEntity::Pre(e) => ("pre", e.offset, e.length),
                tl::enums::MessageEntity::TextUrl(e) => ("text_link", e.offset, e.length),
                tl::enums::MessageEntity::MentionName(e) => ("text_mention", e.offset, e.length),
                tl::enums::MessageEntity::Blockquote(e) if e.collapsed => {
                    ("expandable_blockquote", e.offset, e.length)
                }
                tl::enums::MessageEntity::Blockquote(e) => ("blockquote", e.offset, e.length),
                tl::enums::MessageEntity::FormattedDate(e) => ("date_time", e.offset, e.length),
                tl::enums::MessageEntity::CustomEmoji(e) => ("custom_emoji", e.offset, e.length),
                tl::enums::MessageEntity::BankCard(e) => ("bank_card", e.offset, e.length),
                tl::enums::MessageEntity::TonAddress(e) => ("ton_address", e.offset, e.length),
                tl::enums::MessageEntity::Unknown(e) => ("unknown", e.offset, e.length),
                // Input-only and newer kinds Pyrogram has no type for.
                _ => return None,
            };
            let mut value = json!({"type": ty, "offset": offset, "length": length});
            match entity {
                tl::enums::MessageEntity::TextUrl(e) => {
                    value["url"] = json!(e.url);
                }
                tl::enums::MessageEntity::Pre(e) => {
                    value["language"] = json!(e.language);
                }
                tl::enums::MessageEntity::MentionName(e) => {
                    value["user_id"] = json!(e.user_id);
                }
                tl::enums::MessageEntity::CustomEmoji(e) => {
                    value["custom_emoji_id"] = json!(e.document_id);
                }
                tl::enums::MessageEntity::FormattedDate(e) => {
                    value["unix_time"] = json!(e.date);
                    value["date_time_format"] = json!(date_time_format(e));
                }
                _ => {}
            }
            Some(value)
        })
        .collect();
    if list.is_empty() {
        Value::Null
    } else {
        Value::Array(list)
    }
}
