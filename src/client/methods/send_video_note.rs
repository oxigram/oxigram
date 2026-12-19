use super::*;

#[pymethods]
impl PyClient {
    /// Send a round video note, `length` pixels square. URLs are rejected.
    /// Returns the sent message JSON.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, video_note, duration = 0, length = 1, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
    async fn send_video_note(
        &self,
        chat_id: i64,
        video_note: Py<PyAny>,
        duration: i32,
        length: i32,
        thumb: Option<Py<PyAny>>,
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
