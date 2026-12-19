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
        self.send_document_family(
            chat_id,
            voice,
            None, // no thumb on voice notes (Pyrogram's send_voice has none)
            None, // and no filename attribute either
            caption,
            entities_json,
            false,
            None,
            f64::from(duration),
            0,
            0,
            true, // voice
            None,
            None,
            false,
            FILE_TYPE_VOICE,
            MediaKind::Voice,
            SendOptions {
                silent: disable_notification,
                schedule_date,
                noforwards: protect_content,
            },
            reply_to_message_id,
            reply_markup_json,
        )
        .await
    }
}
