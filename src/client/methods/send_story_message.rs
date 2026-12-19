use super::*;

#[pymethods]
impl PyClient {
    /// Share a story of `from_chat_id` in a chat, as a message. Returns the
    /// sent message.
    #[pyo3(signature = (chat_id, from_chat_id, story_id, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_story_message(
        &self,
        chat_id: i64,
        from_chat_id: i64,
        story_id: i32,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let from_ref = ctx.peer_ref(from_chat_id).await?;
            let media = tl::enums::InputMedia::Story(tl::types::InputMediaStory {
                peer: from_ref.into(),
                id: story_id,
            });
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_STORY,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}
