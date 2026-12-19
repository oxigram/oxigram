use super::*;

#[pymethods]
impl PyClient {
    /// Send a file as a document. `force_document` keeps Telegram from
    /// rendering it as another media kind. Returns the sent message JSON.
    #[pyo3(signature = (chat_id, document, thumb = None, file_name = None, caption = "", entities_json = None, force_document = false, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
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
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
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
