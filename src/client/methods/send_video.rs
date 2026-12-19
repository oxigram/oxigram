use super::*;

#[pymethods]
impl PyClient {
    /// Send a video. Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, video, caption = "", entities_json = None, has_spoiler = false, ttl_seconds = None, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, supports_streaming = true, disable_notification = false, schedule_date = None, protect_content = false, send_options = None, reply_markup_json = None, progress = None))]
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
        send_options: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<String> {
        let options = SendOptions::new(
            disable_notification,
            schedule_date,
            protect_content,
            send_options.as_deref(),
        )?;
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
            options,
            reply_markup_json,
        )
        .await
    }
}
