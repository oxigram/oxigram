use super::*;

#[pymethods]
impl PyClient {
    /// Send a voice note. Returns the sent message (schema `message`).
    #[pyo3(signature = (chat_id, voice, caption = "", entities: "list[dict[str, Any]] | None" = None, duration = 0, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_voice(
        &self,
        chat_id: i64,
        voice: Py<PyAny>,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        duration: i32,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::Voice,
            MediaSend {
                caption: caption.to_string(),
                entities,
                fields: MediaFields {
                    progress,
                    duration: f64::from(duration),
                    ..MediaFields::default()
                },
                ..MediaSend::new(voice)
            },
            options,
            reply_markup,
        )
        .await
    }
}
