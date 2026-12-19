//! `PyClient::send_document` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a document (a file, sent as-is). `document` follows
    /// Pyrogram's four input kinds; `force_document` stops Telegram from
    /// re-rendering it as something else (photos sent as documents).
    /// Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, document, thumb = None, file_name = None, caption = "", entities_json = None, force_document = false, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_document(
        &self,
        chat_id: i64,
        document: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        caption: &str,
        entities_json: Option<String>,
        force_document: bool,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        self.send_document_family(
            chat_id,
            document,
            thumb,
            file_name,
            caption,
            entities_json,
            false, // spoiler
            None,  // ttl
            0.0,   // duration
            0,     // width
            0,     // height
            false, // audio (voice)
            None,  // performer
            None,  // title
            force_document,
            FILE_TYPE_DOCUMENT,
            MediaKind::Document,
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
