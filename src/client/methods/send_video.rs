//! `PyClient::send_video` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a video. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, video, caption = "", parse_mode = "markdown", entities_json = None, has_spoiler = false, ttl_seconds = None, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, supports_streaming = true, disable_notification = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_video(
        &self,
        chat_id: i64,
        video: Py<PyAny>,
        caption: &str,
        parse_mode: &str,
        entities_json: Option<String>,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        duration: f64,
        width: i32,
        height: i32,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        supports_streaming: bool,
        disable_notification: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        self.send_document_family(
            chat_id,
            video,
            thumb,
            file_name,
            caption,
            parse_mode,
            entities_json,
            has_spoiler,
            ttl_seconds,
            duration,
            width,
            height,
            false, // audio
            None,
            None,
            false, // force_file
            FILE_TYPE_VIDEO,
            MediaKind::Video { supports_streaming },
            disable_notification,
            reply_to_message_id,
            reply_markup_json,
        )
        .await
    }
}
