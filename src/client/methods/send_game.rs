use super::*;

#[pymethods]
impl PyClient {
    /// Send one of this bot's games by short name (bots only). Returns the
    /// sent message JSON.
    #[pyo3(signature = (chat_id, game_short_name, disable_notification = false, schedule_date = None, protect_content = false, send_options = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_game(
        &self,
        chat_id: i64,
        game_short_name: String,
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
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::Game(tl::types::InputMediaGame {
                id: tl::enums::InputGame::ShortName(tl::types::InputGameShortName {
                    bot_id: tl::enums::InputUser::UserSelf,
                    short_name: game_short_name,
                }),
            });

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_GAME,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(|message| message.to_string())
    }
}
