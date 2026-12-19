use super::*;

#[pymethods]
impl PyClient {
    /// Send an audio file. Returns the sent message (schema `message`).
    #[pyo3(signature = (chat_id, audio, caption = "", entities: "list[dict[str, Any]] | None" = None, duration = 0, performer = None, title = None, thumb = None, file_name = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_audio(
        &self,
        chat_id: i64,
        audio: Py<PyAny>,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        duration: i32,
        performer: Option<String>,
        title: Option<String>,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::Audio,
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities,
                fields: MediaFields {
                    progress,
                    file_name,
                    duration: f64::from(duration),
                    performer,
                    title,
                    ..MediaFields::default()
                },
                ..MediaSend::new(audio)
            },
            options,
            reply_markup,
        )
        .await
    }
}
