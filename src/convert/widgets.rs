//! HTML widgets (Bot API 10.4): widget messages, the queries widgets send to
//! the bot, and the HTML of a bot's profile widget.

use std::io::Read;

use flate2::read::{GzDecoder, ZlibDecoder};
use grammers_tl_types as tl;
use serde_json::{Value, json};

/// `Message.media` for an HTML widget.
pub(crate) const MEDIA_KIND_WIDGET: &str = "widget";

/// A widget's HTML from its raw `payload`: Telegram sends it gzipped (TDLib's
/// `WidgetManager::get_widget_html`). A payload that isn't compressed is
/// taken as the HTML itself, and bytes that aren't UTF-8 are replaced.
pub(crate) fn widget_html(payload: &[u8]) -> String {
    let mut html = Vec::new();
    if GzDecoder::new(payload).read_to_end(&mut html).is_ok() {
        return String::from_utf8_lossy(&html).into_owned();
    }
    html.clear();
    if ZlibDecoder::new(payload).read_to_end(&mut html).is_ok() {
        return String::from_utf8_lossy(&html).into_owned();
    }
    String::from_utf8_lossy(payload).into_owned()
}

/// Empty strings, which Telegram sends for absent data, as `None`.
fn non_empty(text: Option<&String>) -> Option<&str> {
    text.map(String::as_str).filter(|text| !text.is_empty())
}

/// A `messageMediaWidget` as the Bot API's `Widget`: the shared widget's id
/// (a string), its size (omitted when zero, i.e. not fixed), its HTML and
/// its public and per-message data.
pub(crate) fn widget_json(media: &tl::types::MessageMediaWidget) -> Value {
    json!({
        "id": media.widget_id.map(|id| id.to_string()),
        "width": (media.width > 0).then_some(media.width),
        "height": (media.height > 0).then_some(media.height),
        "html": widget_html(&media.payload),
        "public_data": non_empty(media.public_data.as_ref()),
        "chat_data": non_empty(media.chat_data.as_ref()),
    })
}

#[cfg(test)]
pub(crate) mod tests {
    use std::io::Write;

    use flate2::Compression;
    use flate2::write::GzEncoder;

    use super::*;

    /// `html` as Telegram sends a widget's payload.
    pub(crate) fn gzipped(html: &str) -> Vec<u8> {
        let mut encoder = GzEncoder::new(Vec::new(), Compression::best());
        encoder.write_all(html.as_bytes()).unwrap();
        encoder.finish().unwrap()
    }

    pub(crate) fn raw_widget() -> tl::types::MessageMediaWidget {
        tl::types::MessageMediaWidget {
            is_copy: false,
            can_query: true,
            background_query: false,
            width: 320,
            height: 0,
            payload: gzipped("<b>hi</b>"),
            public_data: Some("{\"n\":1}".into()),
            public_data_hash: Some(7),
            chat_data: Some(String::new()),
            widget_id: Some(99),
        }
    }

    #[test]
    fn widgets_carry_their_html_size_and_data() {
        assert_eq!(
            widget_json(&raw_widget()),
            json!({"id": "99", "width": 320, "height": null, "html": "<b>hi</b>",
                   "public_data": "{\"n\":1}", "chat_data": null})
        );
    }

    #[test]
    fn widget_messages_have_the_widget_kind() {
        let media = tl::enums::MessageMedia::Widget(raw_widget());
        let fields = crate::convert::media_object_fields(Some(&media), &[], &[]);
        assert_eq!(fields["media"], MEDIA_KIND_WIDGET);
        assert_eq!(fields["widget"]["id"], "99");
        assert!(fields["photo"].is_null());
    }

    #[test]
    fn widget_html_is_gunzipped() {
        assert_eq!(widget_html(&gzipped("<p>hé</p>")), "<p>hé</p>");
    }

    #[test]
    fn widget_html_takes_zlib_and_plain_payloads() {
        let mut encoder = flate2::write::ZlibEncoder::new(Vec::new(), Compression::best());
        encoder.write_all(b"<i>z</i>").unwrap();
        assert_eq!(widget_html(&encoder.finish().unwrap()), "<i>z</i>");
        assert_eq!(widget_html(b"<b>plain</b>"), "<b>plain</b>");
    }
}
