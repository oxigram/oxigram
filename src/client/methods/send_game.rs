use super::*;

#[pymethods]
impl PyClient {
    /// Send one of this bot's games by short name (bots only). Returns the
    /// sent message.
    #[pyo3(signature = (chat_id, game_short_name, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_game(
        &self,
        chat_id: i64,
        game_short_name: String,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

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
        .map(Schema)
    }
}
