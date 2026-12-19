use super::*;

#[pymethods]
impl PyClient {
    /// Send a file as a document. `force_document` keeps Telegram from
    /// rendering it as another media kind. Returns the sent message.
    #[pyo3(signature = (chat_id, document, thumb = None, file_name = None, caption = "", entities: "list[dict[str, Any]] | None" = None, force_document = false, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_document(
        &self,
        chat_id: i64,
        document: Py<PyAny>,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        force_document: bool,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::Document,
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities,
                fields: MediaFields {
                    progress,
                    file_name,
                    force_file: force_document,
                    ..MediaFields::default()
                },
                ..MediaSend::new(document)
            },
            options,
            reply_markup,
        )
        .await
    }
}
