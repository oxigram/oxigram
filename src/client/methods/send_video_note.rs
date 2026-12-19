use super::*;

#[pymethods]
impl PyClient {
    /// Send a round video note: the `round_message` video attribute with
    /// `length` as both dimensions, an optional thumb, and no filename
    /// attribute. URLs are rejected, as in Pyrogram. Returns the sent
    /// message JSON (schema `message`).
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, video_note, duration = 0, length = 1, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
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
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        // Pyrogram's send_video_note takes no caption.
        self.send_media_message(
            chat_id,
            MediaKind::VideoNote,
            MediaSend {
                thumb,
                fields: MediaFields {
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
                reply_to_message_id,
            },
            reply_markup_json,
        )
        .await
    }
}
