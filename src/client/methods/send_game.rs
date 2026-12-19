//! `PyClient::send_game` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a game (bot-only) — `messages.sendMedia` with an
    /// `inputMediaGame` referencing our own bot's short name, Pyrogram's
    /// exact mapping (`inputGameShortName` with `inputUserSelf` as the
    /// bot). Returns the sent message JSON (schema `message`), the game
    /// media included.
    ///
    /// Same raw-wire policy as `send_message`: the send itself is a raw
    /// `messages.sendMedia`, so the reply envelope's peer lists are
    /// ingested and the message JSON is built from what the wire echoed.
    #[pyo3(signature = (chat_id, game_short_name, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_game(
        &self,
        chat_id: i64,
        game_short_name: String,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Game(tl::types::InputMediaGame {
                id: tl::enums::InputGame::ShortName(tl::types::InputGameShortName {
                    bot_id: tl::enums::InputUser::UserSelf,
                    short_name: game_short_name,
                }),
            });

            // A game sends an empty message — no caption path; the echo
            // carries the game.
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_GAME,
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
        })
        .await
        .map(|message| message.to_string())
    }
}
