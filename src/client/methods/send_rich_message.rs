use super::*;
use crate::client::media::AlbumItem;
use crate::client::rich_messages::{InputRichMessageArg, RichSend};

#[pymethods]
impl PyClient {
    /// Send a rich message (`messages.sendMessage` with `rich_message`, or
    /// `ephemeral.sendMessage` for an ephemeral send): `rich_message` is
    /// the Bot API's `InputRichMessage` (blocks, or Markdown or HTML the
    /// server parses), and `media` holds the `(media, thumb, meta)` tuple
    /// of each file its media blocks and `tg://` links name, by index.
    /// Returns the sent message.
    #[pyo3(signature = (chat_id, rich_message: "dict[str, Any]", media = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_rich_message(
        &self,
        chat_id: i64,
        rich_message: Arg<InputRichMessageArg>,
        media: Option<Vec<AlbumItem>>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let rich = RichSend::new(rich_message, media)?;

        self.run(move |ctx| async move {
            let rich_message = rich.input(&ctx, Some(chat_id), options.business()).await?;
            if let Some(ephemeral) = &options.ephemeral {
                return send_ephemeral(
                    &ctx,
                    chat_id,
                    ephemeral,
                    Caption::default(),
                    None,
                    reply_markup,
                    Some(rich_message),
                    &options,
                )
                .await
                .map(Schema);
            }
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let random_id = generate_random_id();
            let request = tl::functions::messages::SendMessage {
                no_webpage: false,
                silent: options.silent,
                background: false,
                clear_draft: false,
                peer: peer_ref.into(),
                reply_to: options.input_reply_to(&ctx).await?,
                message: String::new(),
                random_id,
                reply_markup,
                entities: None,
                schedule_date: options.schedule_date,
                schedule_repeat_period: None,
                send_as: None,
                noforwards: options.noforwards,
                update_stickersets_order: false,
                invert_media: false,
                quick_reply_shortcut: None,
                effect: options.effect,
                allow_paid_floodskip: options.paid_floodskip,
                allow_paid_stars: options.paid_stars,
                suggested_post: options.suggested_post.clone(),
                rich_message: Some(rich_message),
            };
            let updates = ctx.invoke_as(options.business(), request).await?;

            ctx.ingest_updates(&updates).await;
            let mut message_value = sent_message_json(
                &updates,
                chat_id,
                "",
                options.reply_to_message_id(),
                random_id,
                None,
            );
            patch_short_sent_chat(&ctx, chat_id, &mut message_value).await;
            tag_business(&mut message_value, options.business());
            Ok(message_value.into())
        })
        .await
    }
}
