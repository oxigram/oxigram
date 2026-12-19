//! `PyClient::send_dice` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send an animated dice — `messages.sendMedia` with an `inputMediaDice`
    /// carrying the emoji (🎲 default, the six Telegram supports). The
    /// value is Telegram's to roll; the echo carries it. Returns the sent
    /// message JSON (schema `message`), the dice media included.
    ///
    /// Same raw-wire policy as `send_message`: the send itself is a raw
    /// `messages.sendMedia`, so the reply envelope's peer lists are
    /// ingested and the message JSON is built from what the wire echoed.
    #[pyo3(signature = (chat_id, emoji = "🎲", disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_dice(
        &self,
        chat_id: i64,
        emoji: &str,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let emoji = emoji.to_string();
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Dice(tl::types::InputMediaDice { emoticon: emoji });

            // A dice sends an empty message — no caption path; the echo
            // carries the rolled value.
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_DICE,
                Caption::default(),
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to_message_id,
                },
                reply_markup,
            )
            .await
            .map(|message| message.to_string())
        })
        .await
    }
}
