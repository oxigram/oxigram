//! `PyClient::send_sticker` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a static `.webp` or animated `.tgs` sticker — the document
    /// family's sticker tier, Pyrogram's exact mapping: a plain uploaded
    /// document with just a filename attribute (Telegram marks it a
    /// sticker from the mime, `image/webp` as the fallback), URLs fetched
    /// by Telegram, and sticker `file_id`s re-sent statelessly. Pyrogram's
    /// signature carries no caption and no spoiler — the wire message is
    /// empty. Returns the sent message JSON (schema `message`), the
    /// sticker media included.
    #[pyo3(signature = (chat_id, sticker, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_sticker(
        &self,
        chat_id: i64,
        sticker: Py<PyAny>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        self.send_document_family(
            chat_id,
            sticker,
            None, // stickers take no thumb (Pyrogram's send_sticker has none)
            file_name,
            "", // Pyrogram's send_sticker sends no caption
            None,
            false,
            None,
            0.0,
            0,
            0,
            false, // audio
            None,
            None,
            false, // force_file
            FILE_TYPE_STICKER,
            MediaKind::Sticker,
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
