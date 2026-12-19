use super::*;

#[pymethods]
impl PyClient {
    /// Send a file as a document. `force_document` keeps Telegram from
    /// rendering it as another media kind. Returns the sent message.
    #[pyo3(signature = (chat_id, document, thumb = None, file_name = None, caption = "", entities_json = None, force_document = false, send_options = None, reply_markup_json = None, progress = None))]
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
        send_options: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options.as_deref())?;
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
