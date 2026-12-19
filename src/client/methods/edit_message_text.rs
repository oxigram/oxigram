//! `PyClient::edit_message_text` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Edit the text of an existing message; returns the edited message JSON
    /// (schema `message`).
    ///
    /// Goes straight to the raw `messages.editMessage` so the reply, which
    /// carries the edited message, is not discarded (grammers' convenience
    /// method returns nothing).
    #[pyo3(signature = (chat_id, message_id, text, link_preview = true, reply_markup_json = None, entities_json = None))]
    async fn edit_message_text(
        &self,
        chat_id: i64,
        message_id: i32,
        text: String,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        let entities = entities_from_json(entities_json.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let entities = resolve_mention_entities(&ctx.session, entities).await;

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::EditMessage {
                    no_webpage: !link_preview,
                    invert_media: false,
                    peer: peer_ref.into(),
                    id: message_id,
                    message: Some(text.clone()),
                    media: None,
                    reply_markup,
                    entities,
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

            Ok(edited_message_json(&updates, chat_id, message_id, &text).to_string())
        })
        .await
    }
}
