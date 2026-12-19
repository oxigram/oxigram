use super::*;

#[pymethods]
impl PyClient {
    /// Send a text message with the entities the Python layer parsed;
    /// `web_page_json` picks its link preview (see [`web_page_media`]).
    /// Returns the sent message JSON.
    #[pyo3(signature = (chat_id, text, disable_notification = false, schedule_date = None, protect_content = false, send_options = None, link_preview = true, reply_markup_json = None, entities_json = None, web_page_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message(
        &self,
        chat_id: i64,
        text: String,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        send_options: Option<String>,
        link_preview: bool,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
        web_page_json: Option<String>,
    ) -> PyResult<String> {
        let options = SendOptions::new(
            disable_notification,
            schedule_date,
            protect_content,
            send_options.as_deref(),
        )?;
        let entities = entities_from_json(entities_json.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        let web_page = web_page_media(web_page_json.as_deref())?;

        self.run(move |ctx| async move {
            // A chosen preview is the message's media.
            if let Some(media) = web_page {
                let caption = Caption { text, entities };
                return send_media_and_echo(
                    &ctx,
                    chat_id,
                    media,
                    MEDIA_KIND_WEB_PAGE,
                    caption,
                    options,
                    reply_markup,
                )
                .await
                .map(|message| message.to_string());
            }
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let entities = resolve_mention_entities(&ctx.session, entities).await;

            let random_id = generate_random_id();
            let updates = ctx
                .client
                .invoke(&tl::functions::messages::SendMessage {
                    no_webpage: !link_preview,
                    silent: options.silent,
                    background: false,
                    clear_draft: false,
                    peer: peer_ref.into(),
                    reply_to: options.input_reply_to(&ctx).await?,
                    message: text.clone(),
                    random_id,
                    reply_markup,
                    entities,
                    schedule_date: options.schedule_date,
                    schedule_repeat_period: None,
                    send_as: None,
                    noforwards: options.noforwards,
                    update_stickersets_order: false,
                    invert_media: options.invert_media,
                    quick_reply_shortcut: None,
                    effect: options.effect,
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
                options.reply_to_message_id(),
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
