use super::*;

#[pymethods]
impl PyClient {
    /// Edit the text (or caption) of an existing message; `invert_media`
    /// shows a caption above the media (or the link preview above the
    /// text), and `web_page` picks the link preview (see
    /// [`web_page_media`]). Returns the edited message.
    /// `business_connection_id` edits a business account's message through
    /// its bot's connection.
    #[pyo3(signature = (chat_id, message_id, text, link_preview = true, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, invert_media = false, web_page: "dict[str, Any] | None" = None, business_connection_id = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_text(
        &self,
        chat_id: i64,
        message_id: i32,
        text: String,
        link_preview: bool,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        entities: Option<Arg<Vec<Entity>>>,
        invert_media: bool,
        web_page: Option<Arg<WebPageArg>>,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        let entities = tl_entities(entities)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let web_page = web_page_media(web_page);

        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let entities = resolve_mention_entities(&ctx.session, entities).await;

            let request = tl::functions::messages::EditMessage {
                no_webpage: !link_preview,
                invert_media,
                peer: peer_ref.into(),
                id: message_id,
                message: Some(text.clone()),
                media: web_page,
                reply_markup,
                entities,
                schedule_date: None,
                schedule_repeat_period: None,
                quick_reply_shortcut_id: None,
                rich_message: None,
            };
            let business = business_connection_id.as_deref();
            let updates = ctx.invoke_as(business, request).await?;

            ctx.ingest_updates(&updates).await;

            let mut edited = edited_message_json(&updates, chat_id, message_id, &text);
            tag_business(&mut edited, business);
            Ok(edited.into())
        })
        .await
    }
}
