//! `PyClient::send_voice` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a voice note. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, voice, caption = "", entities_json = None, duration = 0, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_voice(
        &self,
        chat_id: i64,
        voice: Py<PyAny>,
        caption: &str,
        entities_json: Option<String>,
        duration: i32,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        // No thumb and no filename attribute on voice notes (Pyrogram's
        // send_voice has neither).
        self.send_document_family(
            chat_id,
            MediaKind::Voice,
            FILE_TYPE_VOICE,
            DocumentSend {
                caption: caption.to_string(),
                entities_json,
                duration: f64::from(duration),
                ..DocumentSend::new(voice)
            },
            SendOptions {
                silent: disable_notification,
                schedule_date,
                noforwards: protect_content,
                reply_to_message_id,
            },
            reply_markup_json,
        )
        .await
    }
}
