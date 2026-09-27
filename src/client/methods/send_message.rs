//! `PyClient::send_message` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a text message; `parse_mode` is "markdown" | "html" | "none";
    /// `reply_markup_json` is the serialized inline keyboard, if any.
    ///
    /// Goes straight to the raw `messages.sendMessage` — same parsing as
    /// before, plus the mention-entity fix-up grammers' high-level send
    /// applies — so the whole reply envelope is kept: the peer lists are
    /// ingested (session + metadata caches) and the message JSON is built
    /// from what the wire echoed instead of grammers' reconstructed
    /// `Message`.
    #[pyo3(signature = (chat_id, text, parse_mode = "markdown", reply_to_message_id = None, link_preview = true, reply_markup_json = None, entities_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message(
        &self,
        chat_id: i64,
        text: String,
        parse_mode: &str,
        reply_to_message_id: Option<i32>,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        // Pyrogram contract: an `entities` list overrides the parse mode —
        // the text is used verbatim (the Python layer's Pyrogram-dialect
        // parser produces this list; M2 parse-mode conformance).
        let entities = entities_from_json(entities_json.as_deref())?;
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);
        let parse_mode = parse_mode.to_string();

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        // Never-seen peer: resolving the full object once
                        // yields the ref to send with *and* caches the chat
                        // metadata the short-sent patch below may need (the
                        // ingest inside the resolve did it) — no second
                        // fetch.
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                // The parser's entity list, or the parse mode the caller
                // asked for when there is none (plain text needs `None` —
                // grammers passes `None` too).
                let (text, entities) = match entities {
                    Some(entities) => (text, entities),
                    None => parse_text(&parse_mode, &text),
                };
                let entities = resolve_mention_entities(&session, entities).await;

                let random_id = generate_random_id();
                let updates = client
                    .invoke(&tl::functions::messages::SendMessage {
                        no_webpage: !link_preview,
                        silent: false,
                        background: false,
                        clear_draft: false,
                        peer: peer_ref.into(),
                        reply_to: reply_to_message_id.map(input_reply_to),
                        message: text.clone(),
                        random_id,
                        reply_markup,
                        entities,
                        schedule_date: None,
                        schedule_repeat_period: None,
                        send_as: None,
                        noforwards: false,
                        update_stickersets_order: false,
                        invert_media: false,
                        quick_reply_shortcut: None,
                        effect: None,
                        allow_paid_floodskip: false,
                        allow_paid_stars: None,
                        suggested_post: None,
                        rich_message: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // Everything the reply carried: peers ingested, message
                // built from the echo (short-sent private sends carry no
                // peer list — the patch below fills the chat).
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;
                let mut message_value = sent_message_json(
                    &updates,
                    chat_id,
                    &text,
                    reply_to_message_id,
                    random_id,
                    None,
                );

                // Private-chat sends come back as `updateShortSentMessage`,
                // which carries no peer list — fill the chat from the
                // full-peer caches.
                patch_short_sent_chat(&client, &session, &peers_full, chat_id, &mut message_value)
                    .await;

                Ok((message_value, refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
