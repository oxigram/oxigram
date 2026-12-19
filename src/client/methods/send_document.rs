use super::*;

#[pymethods]
impl PyClient {
    /// Send a file as a document. `force_document` keeps Telegram from
    /// rendering it as another media kind. Returns the sent message JSON.
    #[pyo3(signature = (chat_id, document, thumb = None, file_name = None, caption = "", entities_json = None, force_document = false, disable_notification = false, schedule_date = None, protect_content = false, send_options = None, reply_markup_json = None, progress = None))]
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
            MediaKind::Document,
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities_json,
                fields: MediaFields {
                    progress,
                    file_name,
                    force_file: force_document,
                    ..MediaFields::default()
                },
                ..MediaSend::new(document)
            },
            options,
            reply_markup_json,
        )
        .await
    }
}
