//! HTML widgets (Bot API 10.4): widget messages, the queries widgets send to
//! the bot, and the HTML of a bot's profile widget.

use std::io::Read;

use flate2::read::{GzDecoder, ZlibDecoder};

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
