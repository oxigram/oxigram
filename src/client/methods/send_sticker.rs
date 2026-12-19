use super::*;

#[pymethods]
impl PyClient {
    /// Send a static `.webp` or animated `.tgs` sticker. Returns the sent
    /// message JSON.
    #[pyo3(signature = (chat_id, sticker, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, send_options = None, reply_markup_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_sticker(
        &self,
        chat_id: i64,
        sticker: Py<PyAny>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        send_options: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<String> {
        let options = SendOptions::new(
            disable_notification,
            schedule_date,
            protect_content,
            send_options.as_deref(),
        )?;
        self.send_media_message(
            chat_id,
            MediaKind::Sticker,
            MediaSend {
                fields: MediaFields {
                    progress,
                    file_name,
                    ..MediaFields::default()
                },
                ..MediaSend::new(sticker)
            },
            options,
            reply_markup_json,
        )
        .await
    }
}
