use super::*;

#[pymethods]
impl PyClient {
    /// Send a video. Returns the sent message (schema `message`).
    #[pyo3(signature = (chat_id, video, caption = "", entities: "list[dict[str, Any]] | None" = None, has_spoiler = false, ttl_seconds = None, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, supports_streaming = true, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_video(
        &self,
        chat_id: i64,
        video: Py<PyAny>,
        caption: &str,
        entities: Option<Arg<Vec<Entity>>>,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        duration: f64,
        width: i32,
        height: i32,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        supports_streaming: bool,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::Video { supports_streaming },
            MediaSend {
                thumb,
                caption: caption.to_string(),
                entities,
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
            reply_markup,
        )
        .await
    }
}
