use super::*;

#[pymethods]
impl PyClient {
    /// Send an animated dice with the given emoji; Telegram rolls the value.
    /// Returns the sent message JSON, value included.
    #[pyo3(signature = (chat_id, emoji = "🎲", disable_notification = false, schedule_date = None, protect_content = false, send_options = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_dice(
        &self,
        chat_id: i64,
        emoji: &str,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        send_options: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let options = SendOptions::new(
            disable_notification,
            schedule_date,
            protect_content,
            send_options.as_deref(),
        )?;
        let emoji = emoji.to_string();
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Dice(tl::types::InputMediaDice { emoticon: emoji });

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_DICE,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
            .map(|message| message.to_string())
        })
        .await
    }
}
