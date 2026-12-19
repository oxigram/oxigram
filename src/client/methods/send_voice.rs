use super::*;

#[pymethods]
impl PyClient {
    /// Send a voice note. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, voice, caption = "", entities_json = None, duration = 0, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_voice(
        &self,
        chat_id: i64,
        voice: Py<PyAny>,
        caption: &str,
        entities_json: Option<String>,
        duration: i32,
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
            MediaKind::Voice,
            MediaSend {
                caption: caption.to_string(),
                entities_json,
                fields: MediaFields {
                    progress,
                    duration: f64::from(duration),
                    ..MediaFields::default()
                },
                ..MediaSend::new(voice)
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
