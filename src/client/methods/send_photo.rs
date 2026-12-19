use super::*;

#[pymethods]
impl PyClient {
    /// Send a photo from a local path, raw bytes (uploaded as `file_name`),
    /// an HTTP(S) URL or a photo `file_id`. Returns the sent message.
    #[pyo3(signature = (chat_id, photo, file_name = None, caption = "", has_spoiler = false, ttl_seconds = None, send_options = None, reply_markup_json = None, entities_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_photo(
        &self,
        chat_id: i64,
        photo: Py<PyAny>,
        file_name: Option<String>,
        caption: &str,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        send_options: Option<String>,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options.as_deref())?;
        self.send_media_message(
            chat_id,
            MediaKind::Photo,
            MediaSend {
                caption: caption.to_string(),
                entities_json,
                fields: MediaFields {
                    progress,
                    file_name,
                    spoiler: has_spoiler,
                    ttl_seconds,
                    ..MediaFields::default()
                },
                ..MediaSend::new(photo)
            },
            options,
            reply_markup_json,
        )
        .await
    }
}
