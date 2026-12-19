use super::*;

#[pymethods]
impl PyClient {
    /// Send a video. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, video, caption = "", entities_json = None, has_spoiler = false, ttl_seconds = None, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, supports_streaming = true, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_video(
        &self,
        chat_id: i64,
        video: Py<PyAny>,
        caption: &str,
        entities_json: Option<String>,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        duration: f64,
        width: i32,
        height: i32,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        supports_streaming: bool,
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
            MediaKind::Video { supports_streaming },
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities_json,
                fields: MediaFields {
                    progress,
                    file_name,
                    spoiler: has_spoiler,
                    ttl_seconds,
                    duration,
                    width,
                    height,
                    ..MediaFields::default()
                },
                ..MediaSend::new(video)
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
