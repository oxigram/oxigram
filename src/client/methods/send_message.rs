use super::*;

#[pymethods]
impl PyClient {
    /// Send a text message with the entities the Python layer parsed.
    /// Returns the sent message JSON.
    #[pyo3(signature = (chat_id, text, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, link_preview = true, reply_markup_json = None, entities_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message(
        &self,
        chat_id: i64,
        text: String,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to: Option<String>,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let entities = entities_from_json(entities_json.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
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
                    reply_to: match &reply_to {
                        Some(reply_to) => reply_to.input(&ctx).await?,
                        None => None,
                    },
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

            ctx.ingest_updates(&updates).await;
            let mut message_value = sent_message_json(
                &updates,
                chat_id,
                &text,
                reply_to.as_ref().and_then(ReplyTo::message_id),
                random_id,
                None,
            );
            // Short-sent replies carry no peers; fill the chat from the cache.
            patch_short_sent_chat(&ctx, chat_id, &mut message_value).await;
            Ok(message_value.to_string())
        })
        .await
    }
}
