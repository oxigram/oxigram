use super::*;

#[pymethods]
impl PyClient {
    /// Send a text message with the entities the Python layer parsed;
    /// `web_page` picks its link preview (see [`web_page_media`]).
    /// Returns the sent message.
    #[pyo3(signature = (chat_id, text, send_options: "dict[str, Any] | None" = None, link_preview = true, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, web_page: "dict[str, Any] | None" = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_message(
        &self,
        chat_id: i64,
        text: String,
        send_options: Option<Arg<SendOptionsArg>>,
        link_preview: bool,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        entities: Option<Arg<Vec<Entity>>>,
        web_page: Option<Arg<WebPageArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let web_page = web_page_media(web_page);

        self.run(move |ctx| async move {
            if let Some(ephemeral) = &options.ephemeral {
                let caption = Caption { text, entities };
                return send_ephemeral(
                    &ctx,
                    chat_id,
                    ephemeral,
                    caption,
                    web_page,
                    reply_markup,
                    None,
                    &options,
                )
                .await
                .map(Schema);
            }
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
                .map(Schema);
            }
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let entities = resolve_mention_entities(&ctx.session, entities).await;

            let random_id = generate_random_id();
            let request = tl::functions::messages::SendMessage {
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
                allow_paid_floodskip: options.paid_floodskip,
                allow_paid_stars: options.paid_stars,
                suggested_post: options.suggested_post.clone(),
                rich_message: None,
            };
            let updates = ctx.invoke_as(options.business(), request).await?;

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
            tag_business(&mut message_value, options.business());
            Ok(message_value.into())
        })
        .await
    }
}
