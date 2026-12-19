use super::*;

#[pymethods]
impl PyClient {
    /// Send an animated dice with the given emoji; Telegram rolls the value.
    /// Returns the sent message, value included.
    #[pyo3(signature = (chat_id, emoji = "🎲", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_dice(
        &self,
        chat_id: i64,
        emoji: &str,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let emoji = emoji.to_string();
        let reply_markup = tl_reply_markup(reply_markup)?;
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
            .map(Schema)
        })
        .await
    }
}
