use super::*;

#[pymethods]
impl PyClient {
    /// Send an audio file. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, audio, caption = "", entities_json = None, duration = 0, performer = None, title = None, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_audio(
        &self,
        chat_id: i64,
        audio: Py<PyAny>,
        caption: &str,
        entities_json: Option<String>,
        duration: i32,
        performer: Option<String>,
        title: Option<String>,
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
            MediaKind::Audio,
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities_json,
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
