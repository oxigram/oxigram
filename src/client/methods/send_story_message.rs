use super::*;

#[pymethods]
impl PyClient {
    /// Share a story of `from_chat_id` in a chat, as a message. Returns the
    /// sent message JSON.
    #[pyo3(signature = (chat_id, from_chat_id, story_id, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_story_message(
        &self,
        chat_id: i64,
        from_chat_id: i64,
        story_id: i32,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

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
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to,
                },
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
