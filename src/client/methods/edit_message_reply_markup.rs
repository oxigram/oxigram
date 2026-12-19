use super::*;

#[pymethods]
impl PyClient {
    /// Edit only the reply markup of a message; returns the edited message.
    #[pyo3(signature = (chat_id, message_id, reply_markup: "dict[str, Any] | None" = None))]
    async fn edit_message_reply_markup(
        &self,
        chat_id: i64,
        message_id: i32,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let reply_markup = tl_reply_markup(reply_markup)?;
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::EditMessage {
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
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            ctx.ingest_updates(&updates).await;
            Ok(edited_message_json(&updates, chat_id, message_id, "").into())
        })
        .await
    }
}
