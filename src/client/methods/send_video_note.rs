use super::*;

#[pymethods]
impl PyClient {
    /// Send a round video note, `length` pixels square. URLs are rejected.
    /// Returns the sent message.
    #[pyo3(signature = (chat_id, video_note, duration = 0, length = 1, thumb = None, file_name = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_video_note(
        &self,
        chat_id: i64,
        video_note: Py<PyAny>,
        duration: i32,
        length: i32,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::VideoNote,
            MediaSend {
                thumb,
                fields: MediaFields {
                    progress,
                    file_name,
                    duration: f64::from(duration),
                    width: length,
                    height: length,
                    ..MediaFields::default()
                },
                ..MediaSend::new(video_note)
            },
            options,
            reply_markup,
        )
        .await
    }
}
