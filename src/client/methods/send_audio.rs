//! `PyClient::send_audio` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send an audio file. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, audio, caption = "", entities_json = None, duration = 0, performer = None, title = None, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_audio(
        &self,
        chat_id: i64,
        audio: Py<PyAny>,
        caption: &str,
        entities_json: Option<String>,
        duration: i32,
        performer: Option<String>,
        title: Option<String>,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        self.send_document_family(
            chat_id,
            audio,
            thumb,
            file_name,
            caption,
            entities_json,
            false,
            None,
            f64::from(duration),
            0,
            0,
            false, // audio (not voice)
            performer,
            title,
            false,
            FILE_TYPE_AUDIO,
            MediaKind::Audio,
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
