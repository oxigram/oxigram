//! `PyClient::edit_message_text` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Edit the text of an existing message; returns the edited message JSON
    /// (schema `message`).
    ///
    /// Goes straight to the raw `messages.editMessage` — using the public
    /// parsers `InputMessage::markdown`/`html` run — so the reply, which
    /// carries the edited message, is not discarded on the way (grammers'
    /// convenience method returns nothing).
    #[pyo3(signature = (chat_id, message_id, text, parse_mode = "markdown", link_preview = true, reply_markup_json = None, entities_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_text(
        &self,
        chat_id: i64,
        message_id: i32,
        text: String,
        parse_mode: &str,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        let entities = entities_from_json(entities_json.as_deref())?;
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let parse_mode = parse_mode.to_string();

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                // The parser's entity list, or the parse mode the caller
                // asked for when there is none (plain text needs `None` —
                // grammers passes `None` too).
                let (text, entities) = match entities {
                    Some(entities) => (text, entities),
                    None => parse_text(&parse_mode, &text),
                };
                let entities = resolve_mention_entities(&session, entities).await;

                let updates = client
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
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;

                Ok((
                    edited_message_json(&updates, chat_id, message_id, &text),
                    refs,
                ))
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
