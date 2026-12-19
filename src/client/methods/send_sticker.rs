use super::*;

#[pymethods]
impl PyClient {
    /// Send a static `.webp` or animated `.tgs` sticker, uploaded as a
    /// plain document with a filename attribute (Telegram recognizes it
    /// from the mime type). Returns the sent message JSON (schema
    /// `message`).
    #[pyo3(signature = (chat_id, sticker, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_sticker(
        &self,
        chat_id: i64,
        sticker: Py<PyAny>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        // Pyrogram's send_sticker takes no thumb and no caption.
        self.send_media_message(
            chat_id,
            MediaKind::Sticker,
            MediaSend {
                fields: MediaFields {
                    file_name,
                    ..MediaFields::default()
                },
                ..MediaSend::new(sticker)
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
