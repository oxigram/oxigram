//! `PyClient::send_message` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a text message with the entity list the Python layer parsed;
    /// `reply_markup_json` is the serialized inline keyboard, if any.
    ///
    /// Goes straight to the raw `messages.sendMessage` so the whole reply
    /// envelope is kept: the peer lists are ingested and the message JSON
    /// is built from what the wire echoed.
    #[pyo3(signature = (chat_id, text, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, link_preview = true, reply_markup_json = None, entities_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message(
        &self,
        chat_id: i64,
        text: String,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        let entities = entities_from_json(entities_json.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            // A never-seen peer is resolved as a full object once: that
            // yields the ref to send with *and* caches the chat metadata the
            // short-sent patch below may need — no second fetch.
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let entities = resolve_mention_entities(&ctx.session, entities).await;

            let random_id = generate_random_id();
            let updates = ctx
                .client
                .invoke(&tl::functions::messages::SendMessage {
                    no_webpage: !link_preview,
                    silent: disable_notification,
                    background: false,
                    clear_draft: false,
                    peer: peer_ref.into(),
                    reply_to: reply_to_message_id.map(input_reply_to),
                    message: text.clone(),
                    random_id,
                    reply_markup,
                    entities,
                    schedule_date,
                    schedule_repeat_period: None,
                    send_as: None,
                    noforwards: protect_content,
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

            // Everything the reply carried: peers ingested, message built
            // from the echo (short-sent private sends carry no peer list —
            // the patch below fills the chat from the full-peer caches).
            ctx.ingest_updates(&updates).await;
            let mut message_value = sent_message_json(
                &updates,
                chat_id,
                &text,
                reply_to_message_id,
                random_id,
                None,
            );
            patch_short_sent_chat(&ctx, chat_id, &mut message_value).await;
            Ok(message_value.to_string())
        })
        .await
    }
}
