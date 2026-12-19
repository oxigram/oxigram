use super::*;

#[pymethods]
impl PyClient {
    /// Send a static `.webp` or animated `.tgs` sticker. Returns the sent
    /// message JSON.
    #[pyo3(signature = (chat_id, sticker, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_sticker(
        &self,
        chat_id: i64,
        sticker: Py<PyAny>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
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
            SendOptions {
                silent: disable_notification,
                schedule_date,
                noforwards: protect_content,
                reply_to,
            },
            reply_markup_json,
        )
        .await
    }
}
