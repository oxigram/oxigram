use super::*;

#[pymethods]
impl PyClient {
    /// Edit only the reply markup of a message; returns the edited message.
    /// `business_connection_id` edits a business account's message.
    #[pyo3(signature = (chat_id, message_id, reply_markup: "dict[str, Any] | None" = None, business_connection_id = None))]
    async fn edit_message_reply_markup(
        &self,
        chat_id: i64,
        message_id: i32,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        let reply_markup = tl_reply_markup(reply_markup)?;
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let request = tl::functions::messages::EditMessage {
                no_webpage: false,
                invert_media: false,
                peer: peer_ref.into(),
                id: message_id,
                // Unset message and media leave both untouched.
                message: None,
                media: None,
                reply_markup,
                entities: None,
                schedule_date: None,
                schedule_repeat_period: None,
                quick_reply_shortcut_id: None,
                rich_message: None,
            };
            let business = business_connection_id.as_deref();
            let updates = ctx.invoke_as(business, request).await?;

            ctx.ingest_updates(&updates).await;
            let mut edited = edited_message_json(&updates, chat_id, message_id, "");
            tag_business(&mut edited, business);
            Ok(edited.into())
        })
        .await
    }
}
