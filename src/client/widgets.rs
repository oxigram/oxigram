//! HTML widgets past Pyrogram 2.0.106 (Bot API 10.4): the widget a widget
//! message carries (`inputMediaWidget`, or `inputMediaWidgetId` for a
//! shared widget sent again), in a message or an inline result.

use grammers_tl_types as tl;
use serde::Deserialize;

use crate::client::bridge::flag;

/// A widget as the Python layer passes it: a new one (`html`, the Bot
/// API's `sendWidget` fields) or a shared one sent again (`widget_id`,
/// `sendSharedWidget`).
#[derive(Deserialize)]
pub(crate) struct WidgetArg {
    #[serde(default)]
    widget_id: Option<i64>,
    #[serde(default)]
    html: String,
    #[serde(default)]
    width: Option<i32>,
    #[serde(default)]
    height: Option<i32>,
    #[serde(default)]
    public_data: Option<String>,
    #[serde(default)]
    chat_data: Option<String>,
    #[serde(default, deserialize_with = "flag")]
    allow_queries: bool,
    #[serde(default, deserialize_with = "flag")]
    is_shared: bool,
}

impl WidgetArg {
    /// The widget as the media of a message.
    pub(crate) fn into_media(self) -> tl::enums::InputMedia {
        match self.widget_id {
            Some(widget_id) => tl::enums::InputMedia::WidgetId(tl::types::InputMediaWidgetId {
                widget_id,
                chat_data: self.chat_data,
            }),
            None => tl::enums::InputMedia::Widget(tl::types::InputMediaWidget {
                allow_queries: self.allow_queries,
                shared_widget: self.is_shared,
                width: self.width.unwrap_or(0),
                height: self.height.unwrap_or(0),
                html: self.html,
                public_data: self.public_data,
                chat_data: self.chat_data,
            }),
        }
    }

    /// The widget as the message an inline result sends, with its caption.
    pub(crate) fn into_inline_message(
        self,
        invert_media: bool,
        message: String,
        entities: Option<Vec<tl::enums::MessageEntity>>,
        reply_markup: Option<tl::enums::ReplyMarkup>,
    ) -> tl::enums::InputBotInlineMessage {
        use tl::enums::InputBotInlineMessage as M;
        match self.widget_id {
            Some(widget_id) => M::WidgetId(tl::types::InputBotInlineMessageWidgetId {
                invert_media,
                widget_id,
                chat_data: self.chat_data,
                reply_markup,
                message,
                entities,
            }),
            None => M::Widget(tl::types::InputBotInlineMessageWidget {
                allow_queries: self.allow_queries,
                shared_widget: self.is_shared,
                invert_media,
                width: self.width.unwrap_or(0),
                height: self.height.unwrap_or(0),
                html: self.html,
                public_data: self.public_data,
                chat_data: self.chat_data,
                reply_markup,
                message,
                entities,
            }),
        }
    }
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    fn arg(value: serde_json::Value) -> WidgetArg {
        serde_json::from_value(value).unwrap()
    }

    #[test]
    fn new_widgets_become_input_media_widget() {
        let media = arg(json!({"html": "<b>x</b>", "width": 300, "height": null,
                               "public_data": "p", "allow_queries": true, "is_shared": null}))
        .into_media();
        let tl::enums::InputMedia::Widget(w) = media else {
            panic!("expected inputMediaWidget")
        };
        assert_eq!((w.html.as_str(), w.width, w.height), ("<b>x</b>", 300, 0));
        assert_eq!(w.public_data.as_deref(), Some("p"));
        assert!(w.allow_queries && !w.shared_widget);
        assert_eq!(w.chat_data, None);
    }

    #[test]
    fn shared_widgets_are_sent_again_by_id() {
        let media = arg(json!({"widget_id": 42, "chat_data": "c"})).into_media();
        let tl::enums::InputMedia::WidgetId(w) = media else {
            panic!("expected inputMediaWidgetId")
        };
        assert_eq!((w.widget_id, w.chat_data.as_deref()), (42, Some("c")));
    }

    #[test]
    fn inline_widgets_carry_their_caption() {
        let message = arg(json!({"html": "<i>y</i>", "is_shared": true})).into_inline_message(
            true,
            "cap".into(),
            None,
            None,
        );
        let tl::enums::InputBotInlineMessage::Widget(w) = message else {
            panic!("expected inputBotInlineMessageWidget")
        };
        assert!(w.shared_widget && w.invert_media);
        assert_eq!(w.message, "cap");
        let message =
            arg(json!({"widget_id": 5})).into_inline_message(false, String::new(), None, None);
        assert!(matches!(
            message,
            tl::enums::InputBotInlineMessage::WidgetId(_)
        ));
    }
}
