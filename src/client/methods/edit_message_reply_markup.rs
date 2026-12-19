//! `PyClient::edit_message_reply_markup` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Edit only the reply markup of a message; returns the edited message
    /// JSON (schema `message`).
    ///
    /// A bare raw `messages.editMessage` — text, caption and media all
    /// unset, exactly Pyrogram's call — so the server swaps nothing but
    /// the keyboard.
    #[pyo3(signature = (chat_id, message_id, reply_markup_json = None))]
    async fn edit_message_reply_markup(
        &self,
        chat_id: i64,
        message_id: i32,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::EditMessage {
                    no_webpage: false,
                    invert_media: false,
                    peer: peer_ref.into(),
                    id: message_id,
                    // No message, no media: the caption and the media stay
                    // exactly as they are.
                    message: None,
                    media: None,
                    reply_markup,
                    entities: None,
                    schedule_date: None,
                    schedule_repeat_period: None,
                    quick_reply_shortcut_id: None,
                    rich_message: None,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            // The reply's peer lists ride along with the edited message;
            // ingest them so nothing the wire returned is lost.
            ctx.ingest_updates(&updates).await;
            Ok(edited_message_json(&updates, chat_id, message_id, "").to_string())
        })
        .await
    }
}
