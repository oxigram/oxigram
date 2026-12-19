//! `PyClient::send_video_note` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a round video note — the document family's video-note tier,
    /// Pyrogram's exact mapping: the `round_message` video attribute with
    /// `duration` and `length` (the square side, both dimensions), a thumb
    /// when one is given, and no filename attribute. URLs are rejected the
    /// way Pyrogram's sender effectively does — its resolution order has
    /// no URL branch for video notes, so an HTTP(S) string reaches the
    /// file-id decoder and fails to decode. Video-note `file_id`s re-send
    /// statelessly. Returns the sent message JSON (schema `message`), the
    /// video-note media included.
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
        // Pyrogram's resolution order for video notes: a file on disk, or a
        // file_id — never a URL ("Sending video notes by a URL is currently
        // unsupported"). Fail the URL the way its file-id decoder failure
        // surfaces: a ValueError-mapped payload.
        if let MediaInput::Url(_) = MediaInput::classify(&video_note, "video_note")? {
            return Err(to_py_err(err_payload(
                "invalid_file_id",
                "Failed to decode the video_note. The value does not represent an existing \
                 local file or valid file id.",
            )));
        }

        self.send_document_family(
            chat_id,
            video_note,
            thumb,
            file_name,
            "", // Pyrogram's send_video_note sends no caption
            None,
            false,
            None,
            f64::from(duration),
            // `length` is the square side — both dimensions, Pyrogram's w/h.
            length,
            length,
            false, // audio
            None,
            None,
            false, // force_file
            FILE_TYPE_VIDEO_NOTE,
            MediaKind::VideoNote,
            SendOptions {
                silent: disable_notification,
                schedule_date,
                noforwards: protect_content,
            },
            reply_to_message_id,
            reply_markup_json,
        )
        .await
    }
}
